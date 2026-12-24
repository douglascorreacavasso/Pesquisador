import unittest
from apk_metadata_r21 import *
PKG='com.example.paper'
URL='https://www.apkmirror.com/apk/a/p/p-1-2-release/p-1-2-android-apk-download/'
class T(unittest.TestCase):
 def m(self,t,url=URL):return parse_metadata(t,PKG,url)
 def test_exact(self):
  x=self.m('Package: '+PKG+'\nVersion: 1.2.3 (42)\nMin: Android 8.0 (API 26)\nTarget: Android 16 (API 36)\narm64-v8a + armeabi-v7a')
  self.assertEqual(x['identity'],'exact_label');self.assertEqual(x['claims']['version'],'1.2.3');self.assertEqual(x['claims']['version_code'],42);self.assertEqual(x['claims']['min_api'],26);self.assertEqual(compatibility(x),'no_x86_64_metadata_translation_not_verified')
 def test_mismatch(self):self.assertEqual(self.m('Package: com.some.other')['identity'],'mismatch')
 def test_multiple(self):self.assertEqual(self.m('Package: '+PKG+'\nPackage: com.other.app')['identity'],'ambiguous_multiple_package_labels')
 def test_title_only(self):self.assertEqual(self.m('Paper Game 1.2')['identity'],'unverified_title_only')
 def test_url_only(self):self.assertEqual(self.m('Paper Game','https://www.appbrain.com/app/x/'+PKG)['identity'],'exact_url_only')
 def test_abi_32(self):self.assertEqual(compatibility(self.m('Architecture\nx86\nAndroid OS\nAndroid 7.0+')),'x86_32_bit_support_not_verified')
 def test_abi64(self):self.assertEqual(compatibility(self.m('Architecture\nx86_64\nMin: Android 10 (API 29)')),'metadata_abi_match_minimum_known')
 def test_min_api(self):self.assertEqual(compatibility(self.m('Architecture\nx86_64\nMin: Android 16 (API 36)')),'incompatible_min_api')
 def test_missing_abi(self):self.assertEqual(compatibility(self.m('Version: 1.0')),'unknown_abi')
 def test_split(self):self.assertEqual(self.m('Download APK Bundle Base APK and 2 splits')['claims']['splits'],2)
 def test_xapk(self):self.assertEqual(self.m('File Format\nXAPK')['claims']['format'],'XAPK')
 def test_sig_separate(self):
  a='a'*64;b='b'*64;x=self.m('APK certificate fingerprints\nSHA-256: '+a+'\nAPK file hashes\nSHA-256: '+b)
  self.assertEqual(x['claims']['certificates'],[{'type':'sha256','value':a}]);self.assertEqual(x['claims']['file_hashes'],[{'type':'sha256','value':b}]);self.assertEqual(compare_signature(x,[a]),'claimed_cert_matches_official_DAL');self.assertEqual(compare_signature(x,[b]),'claimed_cert_mismatch_official_DAL');self.assertFalse(x['download_allowed'])
 def test_uptodown(self):
  x=parse_metadata('Image | Certificate signature | '+('a'*32)+'\nImage | File type | XAPK\nImage | SHA256 | '+('b'*64),PKG,URL,source='uptodown')
  self.assertEqual(x['claims']['certificates'][0]['type'],'md5');self.assertEqual(x['claims']['file_hashes'][0]['type'],'sha256');self.assertEqual(compare_signature(x,['b'*64]),'no_claimed_sha256_certificate')
 def test_dal(self):
  q=[{'target':{'namespace':'android_app','package_name':PKG,'sha256_cert_fingerprints':['AB:'*31+'AB']}},{'target':{'namespace':'android_app','package_name':'com.other','sha256_cert_fingerprints':['cd'*32]}}]
  self.assertEqual(dal_for(q,PKG),['ab'*32])
 def test_dal_empty(self):self.assertEqual(dal_for({},PKG),[])
 def test_seed(self):self.assertTrue(seed_ok('apkmirror_metadata',URL));self.assertFalse(seed_ok('apkmirror_metadata','https://www.apkmirror.com/file.apk'));self.assertFalse(seed_ok('apkpure_metadata','https://apkpure.net/p/'+PKG+'/download'));self.assertTrue(seed_ok('appbrain','https://www.appbrain.com/app/x/'+PKG))
 def test_untrusted_seed(self):self.assertFalse(seed_ok('appbrain','https://evil.test/app/'+PKG));self.assertFalse(safe_http('https://user:pass@www.appbrain.com/app/'+PKG));self.assertFalse(safe_http('https://example.org/p.xapk'))
 def test_website(self):
  p=PublicHTML('https://play.google.com/store/apps/details?id='+PKG);p.feed('<a href="https://www.google.com/url?q=https%3A%2F%2Fexample.org%2F">Website</a><a href="https://other.org/privacy">Privacy Policy</a>');self.assertEqual(extract_developer_links(p),['https://example.org/'])
 def test_variant_isolation(self):
  x=self.m('Package: '+PKG+'\nVersion: 5.2.0 (42)\nArchitecture\narmeabi-v7a\nAll Variants\narm64-v8a\nx86_64')
  self.assertEqual(x['claims']['abi'],['armeabi-v7a']);self.assertEqual(x['claims']['abi_basis'],'first_labelled_architecture')
  self.assertEqual(compatibility(x),'no_x86_64_metadata_translation_not_verified')
 def test_noscript(self):
  p=PublicHTML(URL);p.feed('<script>Package: com.fake</script><div>Package: '+PKG+'</div>');self.assertEqual(self.m(p.text)['identity'],'exact_label')
 def test_no_hash_inference(self):
  x=self.m('SHA-256: '+('a'*64));self.assertEqual(x['claims']['certificates'],[]);self.assertEqual(x['claims']['file_hashes'],[])
if __name__=='__main__':
 unittest.main(verbosity=2)

