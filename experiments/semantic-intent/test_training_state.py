"""Full-state storage contracts; CPU arrays are not model-quality evidence."""
import copy
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch
import training_state as state


class Tensor:
    def __init__(self,value,shape=(1,),dtype='float32'):self.value=value;self.shape=tuple(shape);self.dtype=dtype


def save(path,arrays):
    Path(path).write_text(json.dumps({k:{'value':v.value,'shape':v.shape,'dtype':v.dtype} for k,v in arrays.items()}))


def load(path):return {k:Tensor(**v) for k,v in json.loads(Path(path).read_text()).items()}


class TrainingStateTests(unittest.TestCase):
    def fixture(self,root):
        contract={'sourceDigest':'source','dataDigest':'data','config':{'seed':17,'optimizer':{'learningRate':.0002}},'runtime':{'version':'CPU-only'}}
        params={'w':Tensor(3.)};moments={'w':(Tensor(.1),Tensor(.2))};rng=[Tensor(17,(2,),'uint32')]
        plan=[['row'+str(i)] for i in range(6)]
        journal=[{'update':i+1,'rowIds':plan[i],'loss':.1,'actualBackbonePythonForwards':1} for i in range(2)]
        args={'contract':contract,'parameters':params,'moments':moments,'rng':rng,'step':2,'target':6,'journal':journal,'plan':plan,'save_arrays':save,'is_finite':lambda x:math.isfinite(x.value),'allowed_root':root}
        digest=state.commit(root/'snapshot',**args)
        return args,digest

    def read(self,root,args,digest,**changes):
        kwargs={'expected_sha':digest,'contract':args['contract'],'expected_parameters':args['parameters'],'expected_rng':args['rng'],'plan':args['plan'],'load_arrays':load,'is_finite':args['is_finite'],'allowed_root':root}
        return state.restore(root/'snapshot',**{**kwargs,**changes})

    def rehash(self,root):
        folder=root/'snapshot';m=json.loads((folder/'manifest.json').read_text())
        for name in m['files']:m['files'][name]=state.sha(folder/name)
        (folder/'manifest.json').write_text(json.dumps(m));return state.sha(folder/'manifest.json')

    def test_roundtrip_complete_state_prefix_and_private_atomic_inventory(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);args,digest=self.fixture(root);result=self.read(root,args,digest)
            self.assertEqual(result['step'],2);self.assertEqual(result['target'],6)
            self.assertEqual(result['parameters']['w'].value,3.);self.assertEqual(result['moments']['w'][1].value,.2);self.assertEqual(result['rng'][0].value,17)
            self.assertEqual(result['journal'],args['journal']);self.assertEqual(set(p.name for p in (root/'snapshot').iterdir()),state.FILES)
            self.assertEqual((root/'snapshot').stat().st_mode&0o777,0o700)
            self.assertTrue(all(p.stat().st_mode&0o777==0o600 for p in (root/'snapshot').iterdir()))
            with self.assertRaises(FileExistsError):state.commit(root/'snapshot',**args)
            bad_contract=copy.deepcopy(args['contract']);bad_contract['config']['seed']=18;reader=Mock()
            with self.assertRaises(ValueError):self.read(root,args,digest,contract=bad_contract,load_arrays=reader)
            reader.assert_not_called()
            with self.assertRaises(ValueError):self.read(root,args,'0'*64)

    def test_missing_corrupt_extra_and_symlink_files_are_rejected_before_load(self):
        for case in ['missing','corrupt','extra','symlink']:
            with self.subTest(case=case),tempfile.TemporaryDirectory() as td:
                root=Path(td);args,digest=self.fixture(root);file=root/'snapshot/state.safetensors'
                if case=='missing':file.unlink()
                elif case=='corrupt':file.write_text('corrupted')
                elif case=='extra':(root/'snapshot/extra.json').write_text('{}')
                else:
                    file.rename(root/'outside');file.symlink_to(root/'outside')
                reader=Mock()
                with self.assertRaises((ValueError,FileNotFoundError)):self.read(root,args,digest,load_arrays=reader)
                reader.assert_not_called()

    def test_rehashed_semantic_cursor_plan_and_tensor_repairs_are_rejected(self):
        for case in ['contract','cursor','target','journal','forward','missing-moment','dtype','shape','nonfinite','rng']:
            with self.subTest(case=case),tempfile.TemporaryDirectory() as td:
                root=Path(td);args,digest=self.fixture(root);folder=root/'snapshot'
                if case in ['contract','cursor','target','rng']:
                    m=json.loads((folder/'metadata.json').read_text())
                    if case=='contract':m['contract']['dataDigest']='other'
                    elif case=='cursor':m['step']=3
                    elif case=='target':m['target']=1
                    else:m['rngCount']=0
                    (folder/'metadata.json').write_text(json.dumps(m))
                elif case in ['journal','forward']:
                    rows=[json.loads(x) for x in (folder/'updates.jsonl').read_text().splitlines()]
                    if case=='journal':rows[0]['rowIds']=['wrong']
                    else:rows[0]['actualBackbonePythonForwards']=0
                    (folder/'updates.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in rows))
                else:
                    arrays=load(folder/'state.safetensors')
                    if case=='missing-moment':arrays.pop('m0')
                    elif case=='dtype':arrays['p0'].dtype='float16'
                    elif case=='shape':arrays['p0'].shape=(2,)
                    else:arrays['v0'].value=float('inf')
                    save(folder/'state.safetensors',arrays)
                digest=self.rehash(root)
                with self.assertRaises(ValueError):self.read(root,args,digest)

    def test_atomic_write_failures_and_invalid_inputs_leave_no_published_state(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);args,_=self.fixture(root)
            for edit in [{'step':True},{'step':0},{'moments':{}},{'rng':[]},{'target':1},{'journal':[]}]:
                with self.assertRaises(ValueError):state.commit(root/'bad',**{**args,**edit})
            with self.assertRaises(RuntimeError):state.commit(root/'failed',**{**args,'save_arrays':Mock(side_effect=RuntimeError('write failed'))})
            self.assertFalse((root/'failed').exists());self.assertFalse(list(root.glob('.state-*')))
            with patch.object(state.os,'replace',side_effect=OSError('commit interrupted')),self.assertRaises(OSError):state.commit(root/'rename-failed',**args)
            self.assertFalse((root/'rename-failed').exists());self.assertFalse(list(root.glob('.state-*')))
            with self.assertRaises(ValueError):state.commit(root.parent/'escape',**args)
            (root/'link').symlink_to(root/'snapshot',target_is_directory=True)
            with self.assertRaises(ValueError):state.commit(root/'link/nested',**args)


if __name__=='__main__':unittest.main()
