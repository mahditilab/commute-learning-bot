#!/usr/bin/env python3
"""Regression checks for malformed model output (run: python test_post.py). No network, no LLM."""
import json

import post

ITEM = {"candidate": 2, "headline": "عنوان", "summary": "خلاصه.", "why": "دلیل."}

# 2026-10-23 incident: the model returned an item list as TEXT with unescaped inner quotes, so json.loads
# failed and (before the fix) the iteration over characters raised "'str' object has no attribute 'get'".
tricky = '[{"candidate": 4, "headline": "الف", "summary": "ب", "why": "با @Value("#{jobParameters[\'x\']}") بنویسید."}, ' \
         '{"candidate": 5, "headline": "ج", "summary": "د", "why": "ه"}]'
try:
    json.loads(tricky)
    raise SystemExit("test data should not be valid JSON")
except ValueError:
    pass
items = post.as_items(tricky, "java_items")
assert [i["candidate"] for i in items] == [4, 5], items
assert '@Value("#{jobParameters' in items[0]["why"], "inner quotes must survive"

assert post.as_items([ITEM], "x") == [ITEM]                              # clean list is untouched
assert post.as_items(json.dumps([ITEM]), "x") == [ITEM]                  # whole array sent as a JSON string
assert post.as_items([json.dumps(ITEM)], "x") == [ITEM]                  # elements sent as JSON strings
assert post.as_items("no json here", "x") == []                          # unusable text -> nothing, no crash
assert post.as_items(None, "x") == [] and post.as_items(5, "x") == []    # wrong types -> nothing, no crash
# 2026-10-29 live post: "کرده است" / "رسیده است" (krdhst / rsdhst) were swapped for "Red Hat" (rdht) because a
# whole window was compared as one skeleton. Names are now matched word by word.
names = ["Red Hat", "Chamath Palihapitiya", "Brandon Thomas"]
for verb in ("فعال کرده است.", "به وضعیت عمومی رسیده است.", "دسته‌بندی کرده است."):
    assert post.restore_names(verb, names) == verb, post.restore_names(verb, names)
assert post.restore_names("چمث پالیهاپیتیا می‌گوید", names) == "Chamath Palihapitiya می‌گوید"
assert post.restore_names("براندون تامس با Claude", names) == "Brandon Thomas با Claude"
assert post.drop_flagged("نویسندگان مشکلات را بیان می‌کنند. کش سریع است.") == "کش سریع است."
assert post.drop_flagged("این پست روش‌هایی را معرفی می‌کند. eBPF سریع است.") == "eBPF سریع است."
assert post.drop_flagged("در این پست، GKE سریع‌تر شد.") == "GKE سریع‌تر شد."
assert post.fix_script("Google Genie 4 بۀ جهان می‌رسد") == "Google Genie 4 به جهان می‌رسد"
assert post.fix_script("خانۀ ما") == "خانۀ ما"  # ۀ at the end of a longer word stays
print("ok")
