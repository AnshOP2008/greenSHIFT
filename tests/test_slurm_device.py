"""Pure Slurm/custom-MIG proof tests; no scheduler, NVIDIA calls or GPU access."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ml'))
import slurm_device as device

JOB = '''JobId=123 JobName=diagnostic
   UserId=private-account(1015) GroupId=group(1015)
   JobState=RUNNING NumNodes=1 NodeList=node-one
   JOB_GRES=mig:40gb:1
   Nodes=node-one CPU_IDs=0-1 Mem=8192 GRES=mig:40gb:1(IDX:4)
'''
CONFIG = '\n'.join(f'NodeName=node-one Name=mig Type={kind} MultipleFiles=/dev/nvidia{parent},/dev/nvidia-caps/nvidia-cap[{minor-1}-{minor}]' for kind, parent, minor in [('20gb',0,30),('20gb',0,39),('20gb',0,48),('10gb',0,120),('40gb',1,147),('20gb',1,183),('20gb',1,192)])


class SlurmDeviceTests(unittest.TestCase):
    def test_running_own_job_parses_global_index(self):
        self.assertEqual(device.parse_job(JOB,'123',1015,'node-one'),{'type':'40gb','index':4})
        self.assertEqual(device.parse_job(JOB,'123',1015,'node-one.example'),{'type':'40gb','index':4})

    def test_wrong_owner_state_identity_or_node_fails(self):
        for text, job, uid, host in [(JOB,'123',1016,'node-one'), (JOB.replace('RUNNING','COMPLETED'),'123',1015,'node-one'), (JOB,'124',1015,'node-one'), (JOB,'123;bad',1015,'node-one'), (JOB,'123',1015,'other'), (JOB.replace('NumNodes=1','NumNodes=2'),'123',1015,'node-one')]:
            with self.assertRaises(device.DeviceProofError):
                device.parse_job(text,job,uid,host)

    def test_multiple_or_unindexed_resources_fail(self):
        for gres in ['mig:40gb:2(IDX:4-5)', 'mig:40gb:1(IDX:4,5)', 'gpu:40gb:1(IDX:4)', 'mig:40gb:1', 'mig:40gb:1(IDX:4),mig:20gb:1(IDX:0)']:
            with self.assertRaises(device.DeviceProofError):
                device.parse_job(JOB.replace('mig:40gb:1(IDX:4)',gres),'123',1015,'node-one')

    def test_duplicate_scheduler_fields_or_nodes_fail(self):
        for text in [JOB+'JobId=123\n', JOB+' Nodes=node-one GRES=mig:40gb:1(IDX:4)\n']:
            with self.assertRaises(device.DeviceProofError):
                device.parse_job(text,'123',1015,'node-one')

    def test_config_global_index_and_final_capability(self):
        allocation = device.parse_job(JOB,'123',1015,'node-one')
        self.assertEqual(device.parse_gres(CONFIG,'node-one',allocation),{'type':'40gb','minor':147,'parentMinor':1})
        no_node = CONFIG.replace('NodeName=node-one ','')
        self.assertEqual(device.parse_gres(no_node,'node-one',allocation)['minor'],147)

    def test_config_wrong_type_index_or_count_fails(self):
        for allocation in [{'type':'20gb','index':4},{'type':'40gb','index':7},{'type':'40gb','index':-1}]:
            with self.assertRaises(device.DeviceProofError):
                device.parse_gres(CONFIG,'node-one',allocation)
        with self.assertRaises(device.DeviceProofError):
            device.parse_gres(CONFIG.replace('Name=mig','Name=mig Count=2'),'node-one',{'type':'40gb','index':4})

    def test_config_other_nodes_do_not_shift_global_index(self):
        other = 'NodeName=other Name=mig Type=10gb MultipleFiles=/dev/nvidia0,/dev/nvidia-caps/nvidia-cap2\n'
        self.assertEqual(device.parse_gres(other+CONFIG,'node-one',{'type':'40gb','index':4})['minor'],147)

    def test_match_unique_gi_capability_not_ci_minor(self):
        devices=[{'uuid':'MIG-a1','parentMinor':1,'gi':1,'ci':0}, {'uuid':'MIG-b2','parentMinor':1,'gi':5,'ci':0}]
        allocation={'minor':147,'parentMinor':1,'type':'40gb'}
        def gi_cap(d):
            return 'DeviceFileMinor: '+str({1:147,5:183}[d['gi']])+'\n'
        self.assertEqual(device.match_device(devices,allocation,gi_cap),'MIG-a1')
        with self.assertRaises(device.DeviceProofError):
            device.match_device(devices,allocation,lambda _: 'DeviceFileMinor: 148\n')
        with self.assertRaises(device.DeviceProofError):
            device.match_device(devices+devices[:1],allocation,gi_cap)

    def test_multiple_compute_instances_in_same_gi_fail(self):
        devices=[{'uuid':'MIG-a1','parentMinor':1,'gi':1,'ci':0}, {'uuid':'MIG-b2','parentMinor':1,'gi':1,'ci':1}]
        with self.assertRaises(device.DeviceProofError):
            device.match_device(devices,{'minor':147,'parentMinor':1},lambda _: 'DeviceFileMinor: 147\n')

    def test_visibility_preserved_or_assigned_only_after_proof(self):
        for existing in [None,'','-1','MIG-a1']:
            env={} if existing is None else {'CUDA_VISIBLE_DEVICES':existing}
            device.preserve_visibility(env,'MIG-a1')
            self.assertEqual(env['CUDA_VISIBLE_DEVICES'],'MIG-a1')
        for existing in ['0','MIG-other','MIG-a1,MIG-other','NoDevFiles']:
            env={'CUDA_VISIBLE_DEVICES':existing}
            with self.assertRaises(device.DeviceProofError):
                device.preserve_visibility(env,'MIG-a1')
            self.assertEqual(env['CUDA_VISIBLE_DEVICES'],existing)

    def test_native_visibility_is_preserved(self):
        env={'SLURM_JOB_ID':'123','SLURM_JOB_GPUS':'0','CUDA_VISIBLE_DEVICES':'0'}
        before=env.copy()
        self.assertEqual(device.ensure_cuda_assignment(env)['method'],'native-scheduler-environment')
        self.assertEqual(env,before)
        env['CUDA_VISIBLE_DEVICES']='-1'
        with self.assertRaises(device.DeviceProofError):
            device.ensure_cuda_assignment(env)

    def test_capability_metadata_strict(self):
        self.assertEqual(device.capability_minor('DeviceFileMinor: 147\nDeviceFileMode: 256\n'),147)
        for invalid in ['', 'DeviceFileMinor: bad', 'DeviceFileMinor: 147\nDeviceFileMinor: 148\n']:
            with self.assertRaises(device.DeviceProofError):
                device.capability_minor(invalid)


if __name__ == '__main__':
    unittest.main()
