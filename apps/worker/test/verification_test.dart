import 'package:flutter_test/flutter_test.dart';
import 'package:w_ai_worker/verification.dart';
void main(){
 test('contradiction',()=>expect(verifyTemperature('75','57'),Verdict.contradiction));
 test('agreement',()=>expect(verifyTemperature('57','57.5'),Verdict.consistent));
 test('missing',()=>expect(verifyTemperature('','57'),Verdict.missing));
 test('invalid',()=>expect(verifyTemperature('NaN','57'),Verdict.invalid));
}
