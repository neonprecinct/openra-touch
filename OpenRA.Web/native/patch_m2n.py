import sys
p=sys.argv[1]; s=open(p).read()
if 'NP-MISSING' not in s:
    s=s.replace('    if (!m2n)\n        return NULL;','    if (!m2n) {\n        emscripten_log(EM_LOG_CONSOLE, "NP-MISSING-M2N %s", cookie);\n        return NULL;\n    }',1)
    s='#include <emscripten.h>\n'+s
    open(p,'w').write(s)
print("patched m2n")
