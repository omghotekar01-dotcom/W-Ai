enum Verdict { missing, consistent, contradiction, invalid }
Verdict verifyTemperature(String spoken, String observed) {
  if (spoken.trim().isEmpty || observed.trim().isEmpty) return Verdict.missing;
  final a = double.tryParse(spoken), b = double.tryParse(observed);
  if (a == null || b == null || !a.isFinite || !b.isFinite) return Verdict.invalid;
  return (a-b).abs() <= 1 ? Verdict.consistent : Verdict.contradiction;
}
