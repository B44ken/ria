import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
CODE=HERE/'review_freshness.py'
if not CODE.exists(): CODE=HERE.parent/'review_freshness.py'
spec=importlib.util.spec_from_file_location('review_freshness',CODE)
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

class FreshnessTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
  self.stage='build/charge-review/cost-down-18'
  self.progress={'canonical_board':'pcb/ria.kicad_pcb','current_review':'review.md','source_sha256':{},'fabrication_ready':True}
  for n in sorted(r.REQUIRED):
   self.write(n,n.encode());self.progress['source_sha256'][n]=r.sha(n.encode())
  self.write('pcb/review.md','# Review\n\n[current](../build/charge-review/cost-down-18/review.md)\n\n## Historical\n[old](../build/charge-review/cost-down-9/review.md)\n')
  self.write(self.stage+'/review.md','review\n');self.save_progress()
 def write(self,p,data):
  target=self.root/p;target.parent.mkdir(parents=True,exist_ok=True)
  target.write_bytes(data if isinstance(data,bytes) else data.encode())
 def save_progress(self):self.write(self.stage+'/progress.json',json.dumps(self.progress))
 def run_check(self,cls=r.Snapshot):return r.inspect(self.root,cls)
 def test_fresh_is_not_manufacturing_approval(self):
  out=self.run_check();self.assertEqual(out['exit_code'],0);self.assertFalse(out['manufacturing_approval']);self.assertTrue(out['reported_flags_not_revalidated']['fabrication_ready'])
 def test_board_drift(self):
  self.write('pcb/ria.kicad_pcb','edited');out=self.run_check();self.assertEqual(out['exit_code'],2);self.assertEqual(out['changes'][0]['path'],'pcb/ria.kicad_pcb')
 def test_missing_source_is_not_drift(self):
  (self.root/'pcb/ria.kicad_pcb').unlink();out=self.run_check();self.assertEqual(out['exit_code'],3);self.assertEqual(out['status'],'missing_source_inputs')
 def test_current_intro_not_latest_directory(self):
  self.write('build/charge-review/cost-down-99/review.md','later unfinished');self.assertEqual(self.run_check()['active_review'],self.stage+'/review.md')
 def test_duplicate_same_link_is_ok(self):
  self.write('pcb/review.md','[a](../'+self.stage+'/review.md) [b](../'+self.stage+'/review.md)');self.assertEqual(self.run_check()['exit_code'],0)
 def test_two_distinct_current_links_are_ambiguous(self):
  self.write('pcb/review.md','[a](../'+self.stage+'/review.md) [b](../build/charge-review/cost-down-19/review.md)');self.assertEqual(self.run_check()['exit_code'],3)
 def test_no_intro_link_never_uses_historical(self):
  self.write('pcb/review.md','# Review\n## Historical\n[a](../'+self.stage+'/review.md)');self.assertEqual(self.run_check()['exit_code'],3)
 def test_missing_progress(self):
  (self.root/self.stage/'progress.json').unlink();self.assertEqual(self.run_check()['exit_code'],3)
 def test_missing_review(self):
  (self.root/self.stage/'review.md').unlink();self.assertEqual(self.run_check()['exit_code'],3)
 def test_malformed_json(self):
  self.write(self.stage+'/progress.json','{incomplete');self.assertEqual(self.run_check()['exit_code'],3)
 def test_wrong_json_type(self):
  self.write(self.stage+'/progress.json','[]');self.assertEqual(self.run_check()['exit_code'],3)
 def test_empty_manifest(self):
  self.progress['source_sha256']={};self.save_progress();self.assertEqual(self.run_check()['exit_code'],3)
 def test_missing_required_hash(self):
  del self.progress['source_sha256']['pcb/ria.kicad_pro'];self.save_progress();self.assertEqual(self.run_check()['exit_code'],3)
 def test_invalid_digest(self):
  self.progress['source_sha256']['pcb/ria.kicad_pcb']='x'*64;self.save_progress();self.assertEqual(self.run_check()['exit_code'],3)
 def test_uppercase_digest(self):
  self.progress['source_sha256']={n:h.upper() for n,h in self.progress['source_sha256'].items()};self.save_progress();self.assertEqual(self.run_check()['exit_code'],0)
 def test_absolute_source_path_rejected(self):
  self.progress['source_sha256']['/etc/hosts']='0'*64;self.save_progress();self.assertEqual(self.run_check()['exit_code'],3)
 def test_parent_source_path_rejected(self):
  self.progress['source_sha256']['../outside']='0'*64;self.save_progress();self.assertEqual(self.run_check()['exit_code'],3)
 def test_non_normalized_source_path_rejected(self):
  self.progress['source_sha256']['pcb/./extra']='0'*64;self.save_progress();self.assertEqual(self.run_check()['exit_code'],3)
 def test_source_symlink_outside_rejected(self):
  (self.root/'pcb/ria.kicad_pcb').unlink();(self.root/'pcb/ria.kicad_pcb').symlink_to('/etc/hosts');self.assertEqual(self.run_check()['exit_code'],3)
 def test_review_link_escape_rejected(self):
  self.write('pcb/review.md','[x](../../outside/review.md)');self.assertEqual(self.run_check()['exit_code'],3)
 def test_wrong_canonical_board_rejected(self):
  self.progress['canonical_board']='pcb/old.kicad_pcb';self.save_progress();self.assertEqual(self.run_check()['exit_code'],3)
 def test_wrong_current_review_rejected(self):
  self.progress['current_review']='old.md';self.save_progress();self.assertEqual(self.run_check()['exit_code'],3)
 def test_source_edit_during_capture_is_unstable(self):
  root=self.root
  class Editing(r.Snapshot):
   def read(self,n):
    data=super().read(n)
    if n=='pcb/ria.kicad_pro':(root/'pcb/ria.kicad_pcb').write_text('concurrent edit')
    return data
  out=self.run_check(Editing);self.assertEqual(out['exit_code'],4);self.assertIn('pcb/ria.kicad_pcb',out['inputs_changed_during_check'])
 def test_progress_edit_during_capture_is_unstable(self):
  root=self.root;stage=self.stage
  class Editing(r.Snapshot):
   def read(self,n):
    data=super().read(n)
    if n=='pcb/ria.kicad_pro':(root/stage/'progress.json').write_text('{}')
    return data
  self.assertEqual(self.run_check(Editing)['exit_code'],4)
 def test_source_appearing_during_capture_is_unstable(self):
  root=self.root;(root/'pcb/ria.kicad_pcb').unlink()
  class Editing(r.Snapshot):
   def read(self,n):
    data=super().read(n)
    if n=='pcb/ria.kicad_pro':(root/'pcb/ria.kicad_pcb').write_text('new file')
    return data
  self.assertEqual(self.run_check(Editing)['exit_code'],4)
 def test_review_symlink_retarget_during_capture(self):
  root=self.root;review=root/self.stage/'review.md';review.unlink();self.write(self.stage+'/a.md','same');self.write(self.stage+'/b.md','same');review.symlink_to('a.md')
  class Editing(r.Snapshot):
   def read(self,n):
    data=super().read(n)
    if n=='pcb/ria.kicad_pro':review.unlink();review.symlink_to('b.md')
    return data
  self.assertEqual(self.run_check(Editing)['exit_code'],4)
 def test_fenced_and_commented_fake_links_are_ignored(self):
  self.write('pcb/review.md','<!-- [x](../build/charge-review/old/review.md) -->\n```md\n[x](../build/charge-review/old/review.md)\n```\n[a](../'+self.stage+'/review.md)');self.assertEqual(self.run_check()['exit_code'],0)
 def test_no_network_or_absolute_link_selected(self):
  self.write('pcb/review.md','[x](https://example.org/review.md)');self.assertEqual(self.run_check()['exit_code'],3)

 def test_duplicate_json_key_rejected(self):
  raw=json.dumps(self.progress)
  self.write(self.stage+'/progress.json','{"source_sha256": {}, '+raw[1:])
  self.assertEqual(self.run_check()['exit_code'],3)
 def test_inline_code_link_not_selected(self):
  self.write('pcb/review.md','`[current](../'+self.stage+'/review.md)`')
  self.assertEqual(self.run_check()['exit_code'],3)
 def test_fenced_heading_does_not_hide_real_link(self):
  self.write('pcb/review.md','```md\n## Example\n[x](../build/charge-review/old/review.md)\n```\n[a](../'+self.stage+'/review.md)')
  self.assertEqual(self.run_check()['exit_code'],0)
 def test_parent_symlink_retarget_during_capture(self):
  root=self.root;current=root/'build/charge-review/current';current.symlink_to('cost-down-18')
  self.write('pcb/review.md','[a](../build/charge-review/current/review.md)')
  self.write('build/charge-review/new/review.md','same');self.write('build/charge-review/new/progress.json',json.dumps(self.progress))
  class Editing(r.Snapshot):
   def read(self,n):
    data=super().read(n)
    if n=='pcb/ria.kicad_pro':current.unlink();current.symlink_to('new')
    return data
  out=self.run_check(Editing);self.assertEqual(out['exit_code'],4)

 def test_nonstandard_json_constant_rejected(self):
  self.write(self.stage+'/progress.json',json.dumps(self.progress)[:-1]+', "x": NaN}')
  self.assertEqual(self.run_check()['exit_code'],3)
 def test_unterminated_comment_link_not_selected(self):
  self.write('pcb/review.md','<!-- [x](../'+self.stage+'/review.md)')
  self.assertEqual(self.run_check()['exit_code'],3)
 def test_indented_example_link_not_selected(self):
  self.write('pcb/review.md','    [x](../'+self.stage+'/review.md)')
  self.assertEqual(self.run_check()['exit_code'],3)
 def test_escaped_link_not_selected(self):
  self.write('pcb/review.md',r'\[x](../'+self.stage+'/review.md)')
  self.assertEqual(self.run_check()['exit_code'],3)

 def test_title_link_is_selected(self):
  self.write('pcb/review.md','[a](../'+self.stage+'/review.md "Current")')
  self.assertEqual(self.run_check()['exit_code'],0)
 def test_title_link_does_not_hide_ambiguity(self):
  self.write('pcb/review.md','[a](../'+self.stage+'/review.md "Current") [b](../build/charge-review/old/review.md)')
  self.assertEqual(self.run_check()['exit_code'],3)
 def test_reference_style_intro_fails_closed(self):
  self.write('pcb/review.md','[Current][new] [Old](../'+self.stage+'/review.md)\n\n[new]: ../build/charge-review/new/review.md')
  self.assertEqual(self.run_check()['exit_code'],3)

if __name__=='__main__':unittest.main(verbosity=2)
