"""Pure protocol/selection/guard tests: no Torch, model downloads or inference."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ml'))
import zeroshot_probe as probe
import test_frozen_probe as frozen_fixture


class ZeroShotTests(unittest.TestCase):
    def test_protocol_has_exactly_two_fixed_text_sets(self):
        protocol = probe.protocol('manifest-hash', 'cuda')
        self.assertEqual(probe.REVISION, '75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2')
        self.assertEqual([c['candidate'] for c in protocol['candidatesInTieOrder']], ['generic', 'detailed'])
        self.assertEqual(probe.CANDIDATES[0][1], tuple(f'a photo of {label} waste' for label in probe.LABELS))
        self.assertTrue(all(len(texts) == 6 for _, texts in probe.CANDIDATES))
        detailed = probe.CANDIDATES[1][1]
        for index, words in [(0,['cardboard','box']), (1,['glass','bottle','jar']), (2,['metal','can']), (3,['paper','book','newspaper']), (4,['plastic','film','bottle']), (5,['mixed','nonrecyclable'])]:
            self.assertTrue(all(word in detailed[index] for word in words))
        self.assertEqual(protocol['inference'], {'val':29})
        self.assertTrue(protocol['validationPreviouslyUsed'])
        self.assertEqual(protocol['contextOnlyV3ValidationMacroF1'], .6735714285714286)
        self.assertEqual(protocol['runtime']['batchSize'],1)

    def test_logits_ranking_is_fixed_and_finite(self):
        self.assertEqual(probe.prediction([1,1,1,1,1,1]),0)
        self.assertEqual(probe.prediction([-5,-2,0,4,3,1]),3)
        for invalid in [[1], [1,2,3,4,5,float('nan')], [1,2,3,4,5,float('inf')]]:
            with self.assertRaises(ValueError):
                probe.prediction(invalid)

    def test_metrics_represented_classes_and_confusion(self):
        result = probe.metrics(['paper','paper','glass'], ['paper','glass','glass'])
        self.assertAlmostEqual(result['accuracy'],2/3)
        self.assertAlmostEqual(result['macroF1RepresentedClasses'],2/3)
        self.assertEqual(result['perClass']['plastic']['support'],0)
        self.assertEqual(result['perClass']['paper']['precision'],1)
        self.assertEqual(result['perClass']['glass']['recall'],1)
        self.assertEqual(result['confusionMatrix'][3][1],1)
        for actual, predicted in [([],[]), (['paper'],[]), (['invalid'],['paper'])]:
            with self.assertRaises(ValueError):
                probe.metrics(actual,predicted)

    def test_selection_ties_follow_protocol_not_input_order(self):
        results = [{'candidate':'detailed','macroF1RepresentedClasses':.7}, {'candidate':'generic','macroF1RepresentedClasses':.7}]
        self.assertEqual(probe.choose(results)['candidate'],'generic')
        results[0]['macroF1RepresentedClasses'] = .8
        self.assertEqual(probe.choose(results)['candidate'],'detailed')
        with self.assertRaises(ValueError):
            probe.choose(results + [results[0]])

    def test_jobs_are_required_and_cpu_memory_is_reserved(self):
        mem = 'MemAvailable: 8388608 kB\n'
        for device in ['cuda','cpu']:
            with self.assertRaisesRegex(RuntimeError,'SLURM_JOB_ID'):
                probe.require_job(device,{},mem)
        with self.assertRaisesRegex(RuntimeError,'GPU allocation'):
            probe.require_job('cuda',{'SLURM_JOB_ID':'1','SLURM_CPUS_PER_TASK':'2'})
        probe.require_job('cuda',{'SLURM_JOB_ID':'1','SLURM_CPUS_PER_TASK':'2','SLURM_JOB_GPUS':'0','CUDA_VISIBLE_DEVICES':'0'})
        with self.assertRaisesRegex(RuntimeError,'reserve'):
            probe.require_job('cpu',{'SLURM_JOB_ID':'1','SLURM_CPUS_PER_TASK':'2'},mem)
        env = {'SLURM_JOB_ID':'1','SLURM_CPUS_PER_TASK':'2','SLURM_MEM_PER_NODE':'8192'}
        self.assertEqual(probe.require_job('cpu',env,mem),8*1024**3)
        with self.assertRaisesRegex(RuntimeError,'available'):
            probe.require_job('cpu',env,'MemAvailable: 8388607 kB\n')

    def test_jobs_require_two_allocated_cpus(self):
        for cpus in ['0','1']:
            with self.assertRaisesRegex(RuntimeError,'two CPUs'):
                probe.require_job('cuda',{'SLURM_JOB_ID':'1','SLURM_CPUS_PER_TASK':cpus})

    def test_reader_never_opens_test_or_original_images(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest, _ = frozen_fixture.ProbeGuards.fixture(self,directory)
            rows = probe.development_rows(manifest)
            self.assertEqual(len(rows),118)
            self.assertEqual(sum(row['split']=='val' for row in rows),29)
            self.assertTrue(all(row['source']=='taco' and row['split']!='test' for row in rows))

    def test_consumed_source_is_rejected_before_reading_images(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest, provenance = frozen_fixture.ProbeGuards.fixture(self,directory)
            provenance['excludedSourceImageIds'] = [0]
            (Path(directory)/'provenance.json').write_text(json.dumps(provenance))
            with self.assertRaisesRegex(ValueError,'Consumed'):
                probe.development_rows(manifest)

    def test_outputs_refuse_overwriting(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'protocol.json'
            probe.write(path,{'first':True})
            with self.assertRaises(FileExistsError):
                probe.write(path,{'first':False})
            self.assertEqual(json.loads(path.read_text()),{'first':True})


if __name__ == '__main__':
    unittest.main()
