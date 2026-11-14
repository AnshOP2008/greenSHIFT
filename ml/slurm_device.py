"""Read-only Slurm custom-MIG verification before importing any CUDA framework.

No scheduler environment is fabricated; no GPU settings or cgroups are changed.
"""
import ctypes
import os
from pathlib import Path
import re
import shlex
import socket
import subprocess
import sys


class DeviceProofError(RuntimeError):
    pass


def _field(text, name):
    values = re.findall(r'(?<!\S)' + re.escape(name) + r'=(\S+)', text)
    if len(values) != 1:
        raise DeviceProofError('Ambiguous or missing scheduler field: ' + name)
    return values[0]


def _same_node(actual, hostname):
    return actual in {hostname, hostname.split('.')[0]}


def parse_job(text, job_id, uid, hostname):
    """Accept exactly one own running single-node job and one indexed MIG."""
    if not re.fullmatch(r'[0-9]+', str(job_id)) or _field(text, 'JobId') != str(job_id):
        raise DeviceProofError('Scheduler job identity mismatch')
    owner = re.fullmatch(r'[^()\s]+\(([0-9]+)\)', _field(text, 'UserId'))
    if owner is None or int(owner[1]) != uid:
        raise DeviceProofError('Scheduler job is not owned by this user')
    if _field(text, 'JobState') != 'RUNNING' or _field(text, 'NumNodes') != '1':
        raise DeviceProofError('Require a running single-node job')
    if not _same_node(_field(text, 'NodeList'), hostname):
        raise DeviceProofError('Scheduler node does not match this host')
    node_records = re.findall(r'^\s*Nodes=(\S+)[^\n]*?\bGRES=(\S+)', text, flags=re.M)
    if len(node_records) != 1 or not _same_node(node_records[0][0], hostname):
        raise DeviceProofError('Require one local indexed GRES record')
    allocated = re.fullmatch(r'mig:([A-Za-z0-9_.-]+):1\(IDX:([0-9]+)\)', node_records[0][1])
    if allocated is None:
        raise DeviceProofError('Require exactly one typed custom MIG resource')
    return {'type': allocated[1], 'index': int(allocated[2])}


def parse_gres(text, hostname, allocation):
    """Map the global custom-mig index in node configuration order to a cap minor."""
    entries = []
    for raw in text.splitlines():
        line = raw.split('#', 1)[0].strip()
        if not line:
            continue
        fields = {}
        for token in shlex.split(line):
            if '=' not in token:
                raise DeviceProofError('Unsupported GRES configuration syntax')
            key, value = token.split('=', 1)
            if key.lower() in fields:
                raise DeviceProofError('Duplicate GRES configuration field')
            fields[key.lower()] = value
        node = fields.get('nodename')
        if node and not _same_node(node, hostname):
            # Hostlist/range syntax is deliberately unsupported, never guessed.
            if any(c in node for c in '[],'):
                raise DeviceProofError('Unsupported node hostlist in GRES configuration')
            continue
        if fields.get('name') != 'mig':
            continue
        if fields.get('count', '1') != '1' or 'multiplefiles' not in fields:
            raise DeviceProofError('Require one MultipleFiles custom MIG per entry')
        entries.append(fields)
    index = allocation['index']
    if index < 0 or index >= len(entries):
        raise DeviceProofError('Allocated MIG index is absent from node configuration')
    entry = entries[index]
    if entry.get('type') != allocation['type']:
        raise DeviceProofError('Allocated MIG type does not match node configuration')
    # MultipleFiles lists the parent GPU, GI access and capability access in that order.
    # Permit literal cap files or one bounded final range, never a shell glob.
    files = entry['multiplefiles']
    if not re.match(r'^/dev/nvidia[0-9]+,', files):
        raise DeviceProofError('MIG MultipleFiles must begin with one physical GPU')
    match = re.search(r'/dev/nvidia-caps/nvidia-cap(?:([0-9]+)|\[([0-9]+)-([0-9]+)\])$', files)
    if match is None:
        raise DeviceProofError('Missing final instance capability file')
    if match[1] is not None:
        minor = int(match[1])
    else:
        first, last = int(match[2]), int(match[3])
        if first >= last or last - first > 64:
            raise DeviceProofError('Invalid capability range')
        minor = last
    parent = int(re.match(r'^/dev/nvidia([0-9]+),', files)[1])
    return {'minor': minor, 'parentMinor': parent, 'type': allocation['type']}


def capability_minor(text):
    values = re.findall(r'^DeviceFileMinor:\s*([0-9]+)\s*$', text, flags=re.M)
    if len(values) != 1:
        raise DeviceProofError('Invalid NVIDIA instance capability metadata')
    return int(values[0])


def match_device(devices, allocated, read_capability):
    matches = []
    for device in devices:
        if device['parentMinor'] != allocated['parentMinor']:
            continue
        if capability_minor(read_capability(device)) == allocated['minor']:
            if not re.fullmatch(r'MIG-[A-Za-z0-9/-]+', device['uuid']):
                raise DeviceProofError('Invalid MIG UUID')
            matches.append(device)
    if len(matches) != 1:
        raise DeviceProofError('Allocated capability must match exactly one NVML MIG device')
    return matches[0]['uuid']


def nvml_devices():
    """Enumerate read-only MIG handles and their parent minor / GI / CI IDs."""
    lib = ctypes.CDLL('libnvidia-ml.so.1')
    handle, uint = ctypes.c_void_p, ctypes.c_uint
    def bind(name, types):
        function = getattr(lib, name)
        function.argtypes, function.restype = types, ctypes.c_int
        return function
    init = bind('nvmlInit_v2', [])
    shutdown = bind('nvmlShutdown', [])
    count = bind('nvmlDeviceGetCount_v2', [ctypes.POINTER(uint)])
    physical = bind('nvmlDeviceGetHandleByIndex_v2', [uint, ctypes.POINTER(handle)])
    minor = bind('nvmlDeviceGetMinorNumber', [handle, ctypes.POINTER(uint)])
    maximum = bind('nvmlDeviceGetMaxMigDeviceCount', [handle, ctypes.POINTER(uint)])
    mig = bind('nvmlDeviceGetMigDeviceHandleByIndex', [handle, uint, ctypes.POINTER(handle)])
    uuid = bind('nvmlDeviceGetUUID', [handle, ctypes.POINTER(ctypes.c_char), uint])
    gi = bind('nvmlDeviceGetGpuInstanceId', [handle, ctypes.POINTER(uint)])
    ci = bind('nvmlDeviceGetComputeInstanceId', [handle, ctypes.POINTER(uint)])
    def checked(status):
        if status != 0:
            raise DeviceProofError('Read-only NVML query failed')
    checked(init())
    result = []
    try:
        total = uint()
        checked(count(ctypes.byref(total)))
        for index in range(total.value):
            parent, parent_minor, slots = handle(), uint(), uint()
            checked(physical(index, ctypes.byref(parent)))
            checked(minor(parent, ctypes.byref(parent_minor)))
            status = maximum(parent, ctypes.byref(slots))
            if status == 3:  # NVML_ERROR_NOT_SUPPORTED: non-MIG physical GPU.
                continue
            checked(status)
            for slot in range(slots.value):
                child = handle()
                status = mig(parent, slot, ctypes.byref(child))
                if status == 6:  # NVML_ERROR_NOT_FOUND: unoccupied MIG slot.
                    continue
                checked(status)
                identifier, gpu_instance, compute_instance = ctypes.create_string_buffer(128), uint(), uint()
                checked(uuid(child, identifier, len(identifier)))
                checked(gi(child, ctypes.byref(gpu_instance)))
                checked(ci(child, ctypes.byref(compute_instance)))
                result.append({'uuid': identifier.value.decode('ascii'), 'parentMinor': parent_minor.value,
                               'gi': gpu_instance.value, 'ci': compute_instance.value})
    finally:
        checked(shutdown())
    return result


def preserve_visibility(environ, uuid):
    existing = environ.get('CUDA_VISIBLE_DEVICES')
    if existing not in {None, '', '-1', uuid}:
        raise DeviceProofError('Existing CUDA visibility differs from verified allocation')
    environ['CUDA_VISIBLE_DEVICES'] = uuid


def ensure_cuda_assignment(environ=None):
    environ = os.environ if environ is None else environ
    job_id = environ.get('SLURM_JOB_ID', '')
    if not re.fullmatch(r'[0-9]+', job_id):
        raise DeviceProofError('Numeric scheduler job identity required')
    visible = environ.get('CUDA_VISIBLE_DEVICES')
    native = environ.get('SLURM_JOB_GPUS') or environ.get('SLURM_STEP_GPUS')
    if native:
        if visible in {None, '', '-1', 'NoDevFiles'}:
            raise DeviceProofError('Native scheduler CUDA visibility is disabled')
        return {'method': 'native-scheduler-environment', 'visibilityPreserved': True}
    if 'torch' in sys.modules:
        raise DeviceProofError('Custom MIG assignment must precede Torch import')
    job_id = environ.get('SLURM_JOB_ID', '')
    if not re.fullmatch(r'[0-9]+', job_id):
        raise DeviceProofError('Numeric scheduler job identity required')
    if not hasattr(os, 'getuid'):
        raise DeviceProofError('Custom MIG verification requires Linux user identity')
    completed = subprocess.run(['scontrol', '-dd', 'show', 'job', job_id], check=True,
                               capture_output=True, text=True, timeout=10)
    allocation = parse_job(completed.stdout, job_id, os.getuid(), socket.gethostname())
    allocated = parse_gres(Path('/etc/slurm/gres.conf').read_text(), socket.gethostname(), allocation)
    def read_capability(device):
        root = Path('/proc/driver/nvidia/capabilities', 'gpu' + str(device['parentMinor']),
                    'mig', 'gi' + str(device['gi']))
        # This site's GRES binds the GI capability, not the CI capability.
        # Also require the specific NVML compute-instance capability to exist.
        capability_minor((root / ('ci' + str(device['ci'])) / 'access').read_text())
        return (root / 'access').read_text()
    verified = match_device(nvml_devices(), allocated, read_capability)
    preserve_visibility(environ, verified)
    return {'method': 'verified-custom-mig', 'runningOwnSingleNodeJob': True,
            'resourceType': allocated['type'], 'deviceCount': 1,
            'capabilityMatched': True, 'visibilityPreservedOrSafelyAssigned': True}


if __name__ == '__main__':
    import json
    print(json.dumps(ensure_cuda_assignment()))
