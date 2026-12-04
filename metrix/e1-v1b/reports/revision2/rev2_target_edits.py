"""METRIX-E1-V1B revision 2 and freeze: the edits to TARGET_SPACE.json, as (JSON location, items, old text, new text).

Text replacements on the file bytes (the hand formatting of the file is kept). Each old text must occur exactly once
when its edit is applied. Applied to TARGET_SPACE.json at c7ef183d459115f63b9abfd068cd7cb4e3d5ef33 they give the
revised file, which must parse as JSON; check: make_rev2_changes.py. Items: part 1 of
tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md.
"""

REC = "metrix/e1-v1b/tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md"


def edits(base):
    E = []

    def ed(section, items, old, new):
        E.append((section, items, old, new))

    # item 5: status fields
    ed("version, status, frozen", "5", '''  "version": "v1b-draft",
  "status": "AWAITING_REVIEW_GATE",
  "frozen": null,''', '''  "version": "v1b",
  "status": "PROTOCOL_FROZEN",
  "frozen": {
    "approved_by": "Owner",
    "approval_date_jst": "2026-12-05",
    "received_utc": "2026-12-04T15:26:53Z",
    "approval_record": "%s (issuing the message is the approval)",
    "review_gate": "revision 2, items 1-5 of part 1 of the same record (protocol section 17); revision 1 accepted by the Review Gate on 2026-12-05 (same record)",
    "condition": "revision 2 done and no BLOCKER and no unfixed substantive MAJOR in its review (part 3 of the same record)",
    "freeze_record": "metrix/e1-v1b/PROTOCOL_FROZEN (full hash of the freeze commit; sha256 of the protocol and the four JSON files at that commit)",
    "tag": "metrix-e1-v1b-frozen, pointing to the freeze commit, pushed by the Owner"
  },''' % REC)
    # item 1: method_rule
    ed("iso.method_rule", "1",
       'its remaining seeds are NOT_RUN and the method is NOT_REACHED at 0.80 and 0.70",',
       'its remaining seeds are NOT_RUN and the method is NOT_REACHED at 0.80; after the early end its status at 0.70 is still decided by this rule, a seed NOT_RUN counting as not REACHED at every t: comparable at 0.70 if the last seed (303) triggered the early end and all three seeds are REACHED at 0.70, not comparable if any seed is NOT_RUN (revision 2 item 1)",')
    # item 2: gpu
    ed("gpu.gpu_hours_limit, _status, _reason (new), _rule, _alternative, st7", "2", '''    "gpu_hours_limit": null,
    "gpu_hours_limit_status": "PENDING_OWNER (protocol section 15 item 1)",
    "gpu_hours_limit_suggested": 10.5,
    "gpu_hours_limit_rule": "smallest H with E <= 0.875 H at t_chk = 25 s, rounded up to 0.5 h (revision 1 item 7): 9.102 / 0.875 = 10.402 -> 10.5; with H = 10.5 the ST11 bound 9.1875 h holds for a measured t_chk <= 25.37 s",
    "gpu_hours_limit_alternative": "9.5 (if the planning value t_chk = 20.13 s is adopted)",
    "st7": "H",''', '''    "gpu_hours_limit": 12,
    "gpu_hours_limit_status": "DECIDED by the Owner, 2026-12-05 (%s part 1 item 2; protocol sections 12, 13, 15 item 1)",
    "gpu_hours_limit_reason": "the t_chk planning value 25 s has no measurement; with H = 10.5 h the t_chk margin is only about 0.37 s; with H = 12 h, E at t_chk = 30 s (10.267 h) is still within the ST11 bound (protocol section 12)",
    "gpu_hours_limit_suggested": 10.5,
    "gpu_hours_limit_rule": "revision-1 suggestion (record): smallest H with E <= 0.875 H at t_chk = 25 s, rounded up to 0.5 h (revision 1 item 7): 9.102 / 0.875 = 10.402 -> 10.5; with H = 10.5 h, E equals the ST11 bound 9.1875 h at t_chk = 25.3667 s (other constants as in v1), a margin of about 0.37 s",
    "gpu_hours_limit_alternative": "9.5 (record: by the same rule, had the planning value t_chk = 20.13 s been adopted)",
    "st7": "H = 12 hours",''' % REC)
    ed("gpu.st11_bound, st11_t_chk_at_bound (new)", "2",
       '"st11_bound": "0.875 * H",',
       '"st11_bound": "0.875 * H = 0.875 * 12 = 10.5 hours",\n'
       '    "st11_t_chk_at_bound": "with the other constants as in v1, E equals 10.5 h at t_chk = 41612264124221673/1342400000000000 s = 30.998408912... s (exact), 30.99 s rounded down to 0.01 s; E = 9.102 h at t_chk = 25 s and 10.267 h at 30 s (reports/authoring/compute_estimate_v1b.txt, OWNER H); planning only: the formal run puts the preflight measurements into ST11",')
    ed("gpu.t_chk_planning_value_seconds (renamed), t_chk_status", "2", '''    "t_chk_planning_value_suggested_seconds": 25.0,
    "t_chk_status": "PENDING_OWNER (planning value only; protocol section 15 item 2); the formal run uses the preflight measurement",''',
       '''    "t_chk_planning_value_seconds": 25.0,
    "t_chk_status": "DECIDED (revision 2 item 2; protocol section 15 item 2): planning value 25 s, used only to set H; the formal run uses the preflight measurement in ST11",''')
    # items 4d, 1, 4c: segments
    ed("segments.order (segment T)", "4d",
       '{"segment": "T", "content": "GPU trial (step T)"},',
       '{"segment": "T", "content": "GPU trial (step T); before the formal run, not part of it (revision 2 item 4d)"},')
    ed("segments.formal_run (new)", "4d",
       '''      {"segment": "7", "content": "step 9: selection freeze record"}
    ],''', '''      {"segment": "7", "content": "step 9: selection freeze record"}
    ],
    "formal_run": "segments 1 to 7; segment T is not part of the formal run (protocol section 10 a; revision 2 item 4d)",''')
    ed("segments.method_early_end", "1",
       'go to the next segment; the method is also NOT_REACHED at t = 0.70",',
       'go to the next segment. After the early end the method\'s status at t = 0.70 is still decided by protocol 6.4 rule 5, a seed NOT_RUN counting as not REACHED at every t: if the last seed (303) triggered the early end and all three seeds are REACHED at 0.70, the method is comparable at 0.70; if any seed is NOT_RUN, it is not comparable at 0.70 (revision 2 item 1)",')
    ed("segments.ST21", "4c",
       '"ST21": "at the end of segment 4, F not comparable at t = 0.80 -> stop; segments 5 and 6 not run;',
       '"ST21": "at the end of segment 4, F not comparable at t = 0.80 -> stop; segments 5 and 6 not run (the seeds of A, and of L unless L is EXCLUDED, are NOT_RUN; protocol 6.8 item 2, 9.6; revision 2 item 4c);')
    # item 2: pending -> owner_decisions
    ed("pending, owner_decisions (new)", "2", '''  "pending": [
    {"field": "gpu.gpu_hours_limit (H)", "status": "PENDING_OWNER", "suggested": 10.5, "basis": "smallest H with E (9.102 h at t_chk 25 s) <= 0.875 H: 10.402 h rounded up to 0.5 h (revision 1 item 7); protocol section 15 item 1"},
    {"field": "gpu.t_chk_planning_value_suggested_seconds", "status": "PENDING_OWNER", "suggested": 25.0, "basis": "largest of the three estimates (22.31 s) rounded up with an allowance for per-check fixed costs; protocol section 15 item 2"}
  ],''', '''  "pending": [],
  "owner_decisions": [
    {"field": "gpu.gpu_hours_limit (H)", "value": 12, "unit": "hours", "st7": "12 hours", "st11_bound": "10.5 hours", "decided": "Owner, 2026-12-05 (%s part 1 item 2)", "suggested_at_authoring": 10.5, "protocol": "sections 12, 13 (ST7, ST11), 15 item 1"},
    {"field": "gpu.t_chk_planning_value_seconds", "value": 25.0, "unit": "seconds", "use": "planning value used only to set H; the formal run uses the preflight measurement in ST11", "decided": "Owner, 2026-12-05 (same record, part 1 item 2)", "suggested_at_authoring": 25.0, "protocol": "sections 12, 15 item 2"}
  ],''' % REC)
    return E


def apply(doc, E):
    for section, items, old, new in E:
        n = doc.count(old)
        if n != 1:
            raise ValueError("edit %s (%s): old text occurs %d times" % (section, items, n))
        doc = doc.replace(old, new)
    return doc
