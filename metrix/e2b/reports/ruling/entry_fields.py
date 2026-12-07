"""Compare the E2B_ENTRIES (and E2_ENTRIES, V1/V1B via the unchanged v1b module) of interpretations.py between two git
revisions, field by field, from the source text (ast; nothing imported). Usage: entry_fields.py <rev_a> <rev_b>"""
import ast, subprocess, sys
P = "metrix/e2b/src/metrix_e2b/interpretations.py"

def src(rev):
    return subprocess.run(["git", "show", "%s:%s" % (rev, P)] if rev != ":staged" else ["git", "show", ":" + P],
                          capture_output=True, text=True, check=True).stdout

def entries(text, name):
    tree = ast.parse(text)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            out = {}
            for d in node.value.elts:
                fields = {}
                for k, v in zip(d.keys, d.values):
                    fields[k.value] = ast.unparse(v) if not isinstance(v, ast.Constant) else v.value
                out[fields["id"]] = fields
            return out
    raise SystemExit("no %s" % name)

a, b = src(sys.argv[1]), src(sys.argv[2])
for name in ("E2_ENTRIES", "E2B_ENTRIES"):
    ea, eb = entries(a, name), entries(b, name)
    print("%s: ids %s -> %s" % (name, list(ea), list(eb)))
    for i in ea:
        keys = sorted(set(ea[i]) | set(eb[i]))
        diff = [k for k in keys if ea[i].get(k) != eb[i].get(k)]
        same = [k for k in keys if k not in diff]
        print("  %s unchanged: %s | changed: %s" % (i, ",".join(same), ", ".join("%s: %r -> %r" % (k, ea[i].get(k), eb[i].get(k)) for k in diff) or "-"))
