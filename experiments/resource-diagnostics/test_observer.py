"""Pure CPU inventories; no actual process/model/GPU inspection in these tests."""
import subprocess
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import observer


class ObserverTests(unittest.TestCase):
    def test_candidates_and_bounded_redacted_parents(self):
        rows=observer.parse_processes('100 1 /bin/zsh\n101 100 /framework/Python\n102 101 /bin/python3.14\n103 102 /bin/node\ninvalid\n104 100 ollama_llama_server')
        self.assertTrue(rows[101]['candidate']);self.assertTrue(rows[102]['candidate']);self.assertTrue(rows[104]['candidate'])
        self.assertFalse(rows[103]['candidate'])
        self.assertEqual([r['pid'] for r in observer.parent_chain(rows[102],rows)],[101,100])
        self.assertEqual(rows[101]['comm'],'Python')
        rows[100]['ppid']=102
        self.assertLessEqual(len(observer.parent_chain(rows[102],rows)),5)
        self.assertEqual(observer.process_key(rows[101]),observer.process_key(rows[101]))

    def test_process_title_is_not_retained_as_arguments(self):
        rows=observer.parse_processes('1 0 npm fake-private-project --a-secret-looking-argument\n2 1 python3 --private-title')
        self.assertEqual(rows[1]['comm'],'opaque-comm')
        self.assertEqual(rows[2]['comm'],'opaque-comm')
        self.assertTrue(rows[2]['candidate'])
        self.assertEqual(len(rows[1]['commDigest']),64)

    def test_only_gpu_or_model_metadata_evidence_is_retained(self):
        self.assertEqual(observer.path_evidence('/framework/Python'),[])
        self.assertEqual(observer.path_evidence('/private/notes.txt'),[])
        for path,kind in [('/env/site-packages/mlx/core.so','mlx-runtime'),('/env/site-packages/torch/lib/libtorch.dylib','torch-runtime-gpu-capability-unresolved'),('/System/Library/Frameworks/Metal.framework/Metal','metal-or-model-accelerator-runtime'),('/private/secret-name.safetensors','model-file-mapping'),('/env/jaxlib/lib.so','other-model-runtime-capability-unresolved')]:
            evidence=observer.path_evidence(path)
            self.assertTrue(any(e['category']==kind for e in evidence))
            self.assertTrue(all(set(e)=={'category','pathDigest'} for e in evidence))
            self.assertNotIn('secret-name',str(evidence))

    def test_parser_does_not_treat_vmmap_header_as_loaded_region(self):
        self.assertEqual(observer.mapped_paths('lsof','p100\nntest\nn/env/site-packages/mlx/core.so\nn/framework/Python'),{'/env/site-packages/mlx/core.so','/framework/Python'})
        text='Path: /metadata/header-only.safetensors\n__TEXT 0000000100000000-0000000100004000 [16K] r-x/r-x SM=COW /framework/Python\n'
        self.assertEqual(observer.mapped_paths('vmmap',text),{'/framework/Python'})
        with self.assertRaises(ValueError):observer.mapped_paths('other','')

    def test_negative_or_denied_scans_never_become_cpu_proof(self):
        complete=[{'status':'complete-snapshot','evidence':[]}]*2
        for scans in [complete,[],[{'status':'unavailable-or-incomplete','evidence':[]}]]:
            result=observer.classify(scans)
            self.assertEqual(result['classification'],'unknown');self.assertTrue(result['hold'])
        positive=observer.classify([{'status':'unavailable-or-incomplete','evidence':[{'category':'mlx-runtime','pathDigest':'x'}]}])
        self.assertEqual(positive['classification'],'possibleGPU');self.assertTrue(positive['hold'])
        self.assertIn('not proof of active',positive['reason'])

    def test_tool_argv_has_no_args_environment_or_content_read_flags(self):
        for tool,output in [('lsof','p123\nn/framework/Python'),('vmmap','__TEXT 0000000100000000-0000000100004000 [16K] r-x/r-x SM=COW /framework/Python')]:
            with patch.object(observer.subprocess,'run',return_value=subprocess.CompletedProcess([],0,output,'')) as call:
                result=observer.run_tool(tool,123)
                self.assertEqual(result['status'],'complete-snapshot')
                command=call.call_args.args[0]
                self.assertEqual(command[-1],'123' if tool=='vmmap' else '-Fn')
                self.assertNotIn('-allSplitLibs',command);self.assertNotIn('-stacks',command);self.assertNotIn('-forkCorpse',command)
                self.assertEqual(result['evidence'],[])
        with patch.object(observer.subprocess,'run',side_effect=subprocess.TimeoutExpired('synthetic',1)):
            self.assertEqual(observer.run_tool('vmmap',1)['status'],'unavailable-or-incomplete')
        with patch.object(observer.subprocess,'run',return_value=subprocess.CompletedProcess([],1,'','access denied')):
            self.assertEqual(observer.run_tool('vmmap',1)['status'],'unavailable-or-incomplete')

    def test_inspection_and_observation_journal_with_synthetic_inventory(self):
        row=observer.parse_processes('100 1 /bin/Python')[100]
        scans={'tool':'synthetic','status':'complete-snapshot','evidence':[]}
        with patch.object(observer,'run_tool',return_value=scans):
            result=observer.inspect(row)
        self.assertEqual(result['classification'],'unknown')
        self.assertEqual(result['process']['pid'],100)
        count=[0]
        def inventory(*args,**kwargs):
            count[0]+=1
            if count[0]==2:raise subprocess.TimeoutExpired('synthetic-ps',1)
            text='100 1 /bin/Python' if count[0]==1 else ''
            return subprocess.CompletedProcess([],0,text,'')
        with tempfile.TemporaryDirectory() as td,patch.object(observer.subprocess,'run',side_effect=inventory),patch.object(observer,'inspect',return_value=result):
            dest=Path(td)/'observed'
            summary=observer.observe(dest,1,.1)
            events=[json.loads(x) for x in (dest/'events.jsonl').read_text().splitlines()]
            self.assertEqual(summary['candidateAppearances'],1)
            self.assertEqual(summary['unknown'],1)
            self.assertEqual(summary['cpuProven'],0)
            self.assertTrue(any(e['event']=='candidate-not-seen' for e in events))
            self.assertTrue(any(e['event']=='process-inventory-unavailable' for e in events))
            with self.assertRaises(FileExistsError):observer.observe(dest,1,.1)
            for duration,interval in [(0,.1),(301,.1),(1,.01)]:
                with self.assertRaises(ValueError):observer.observe(Path(td)/'bad',duration,interval)

if __name__=='__main__':unittest.main()
