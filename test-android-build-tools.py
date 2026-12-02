import copy,hashlib,importlib.util,io,json,tempfile,unittest,zipfile
from pathlib import Path
from android_build_config import validate_request,validate_mobile_source,validate_packaged_sound,write_source_provenance,PERMANENT_CERTIFICATE_SHA256
spec=importlib.util.spec_from_file_location('instrumentation_policy',Path(__file__).with_name('verify-instrumentation-result.py'))
instrument=importlib.util.module_from_spec(spec);spec.loader.exec_module(instrument)

def request():
    return {'source_commit':'a'*40,'source_sha256':'b'*64,'certificate_sha256':PERMANENT_CERTIFICATE_SHA256,
            'version':'0.7.0-alpha','versionCode':7,'update_notes':'Audible saved clips and correct capture orientation.',
            'release_notes':'GSM Android 0.7.0 alpha: reviewed test release notes with device validation limits.'}

class AndroidBuildPolicyTests(unittest.TestCase):
    def test_new_version_derives_exact_output_without_replacing_previous_channel(self):
        config=validate_request(request(),{'versionCode':6})
        self.assertEqual(config['apk_name'],'GSM-Android-0.7.0-alpha.apk')
        self.assertEqual(config['release_tag'],'android-v0.7.0-alpha')
        for code in [5,6]:
            value=request();value['versionCode']=code
            with self.assertRaises(ValueError):validate_request(value,{'versionCode':6})
    def test_signing_identity_change_is_refused(self):
        value=request();value['certificate_sha256']='f'*64
        with self.assertRaises(ValueError):validate_request(value)
    def test_unsafe_source_and_version_are_refused_before_fetch(self):
        for key,value in [('source_commit','main'),('source_sha256','not-a-checksum'),('version','../../old.apk'),('versionCode',True)]:
            item=request();item[key]=value
            with self.assertRaises(ValueError):validate_request(item)
    def fixture(self,root):
        sound=b'fixture-original-save-wave';config=validate_request(request());config['sound_sha256']=hashlib.sha256(sound).hexdigest()
        (root/'app.json').write_text(json.dumps({'expo':{'version':'0.7.0','android':{'package':'app.gsm.mobile','versionCode':7}}}))
        (root/'package.json').write_text(json.dumps({'version':'0.7.0'}))
        raw=root/'modules/gsm-capture/android/src/main/res/raw/gsm_clip_saved.wav';raw.parent.mkdir(parents=True);raw.write_bytes(sound)
        return config,raw,sound
    def test_source_version_and_original_sound_are_bound_before_build(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);config,raw,_=self.fixture(root);validate_mobile_source(root,config)
            (root/'app.json').write_text(json.dumps({'expo':{'version':'0.6.0','android':{'package':'app.gsm.mobile','versionCode':6}}}))
            with self.assertRaises(ValueError):validate_mobile_source(root,config)
            self.fixture_reset(root,config)
            raw.write_bytes(b'changed-sound')
            with self.assertRaises(ValueError):validate_mobile_source(root,config)
    def fixture_reset(self,root,config):
        (root/'app.json').write_text(json.dumps({'expo':{'version':config['version_name'],'android':{'package':'app.gsm.mobile','versionCode':config['version_code']}}}))
    def test_release_apk_must_retain_exact_saved_sound(self):
        config=validate_request(request());sound=b'original';config['sound_sha256']=hashlib.sha256(sound).hexdigest()
        for included,content,valid in [(True,sound,True),(False,sound,False),(True,b'changed',False)]:
            stream=io.BytesIO()
            with zipfile.ZipFile(stream,'w') as archive:
                if included:archive.writestr('res/raw/gsm_clip_saved.wav',content)
            stream.seek(0)
            with zipfile.ZipFile(stream) as archive:
                if valid:validate_packaged_sound(archive,config)
                else:
                    with self.assertRaises(ValueError):validate_packaged_sound(archive,config)
    def test_production_provenance_ignores_tests_but_detects_code_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);config,_,_=self.fixture(root)
            tests=root/'tests';tests.mkdir();(tests/'ui.test.ts').write_text('first test')
            environment={'GITHUB_RUN_ID':'123','GITHUB_SHA':'c'*40}
            first=write_source_provenance(root,request(),config,environment)
            (tests/'ui.test.ts').write_text('corrected test')
            self.assertEqual(first['production_tree_sha256'],write_source_provenance(root,request(),config,environment)['production_tree_sha256'])
            (root/'index.ts').write_text('changed production code')
            self.assertNotEqual(first['production_tree_sha256'],write_source_provenance(root,request(),config,environment)['production_tree_sha256'])
    def test_instrumentation_exit_zero_cannot_hide_failed_or_empty_suite(self):
        instrument.require_success('OK (4 tests)\nINSTRUMENTATION_CODE: -1\n')
        for text in ['FAILURES!!!\nINSTRUMENTATION_CODE: -1','OK (0 tests)\nINSTRUMENTATION_CODE: -1',
                     'OK (4 tests)\nINSTRUMENTATION_CODE: 0','OK (4 tests)\nINSTRUMENTATION_CODE: -1\nProcess crashed']:
            with self.assertRaises(ValueError):instrument.require_success(text)
if __name__=='__main__':unittest.main(verbosity=2)
