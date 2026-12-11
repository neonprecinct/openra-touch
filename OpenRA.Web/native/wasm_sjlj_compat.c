// Compatibility shim: the LLVM bundled with the .NET wasm workload emits calls to
// __wasm_setjmp / __wasm_setjmp_test (newer Emscripten ABI), but the bundled
// Emscripten 3.1.56 compiler-rt only provides the older saveSetjmp/testSetjmp.
// __wasm_longjmp from compiler-rt is reused (it only throws {env, val}).
#include <stdint.h>
#include <stddef.h>

struct np_jmp_buf_impl {
  void* func_invocation_id;
  uint32_t label;
};

void __wasm_setjmp(void* env, uint32_t label, void* func_invocation_id) {
  struct np_jmp_buf_impl* jb = (struct np_jmp_buf_impl*)env;
  jb->func_invocation_id = func_invocation_id;
  jb->label = label;
}

uint32_t __wasm_setjmp_test(void* env, void* func_invocation_id) {
  struct np_jmp_buf_impl* jb = (struct np_jmp_buf_impl*)env;
  if (jb->func_invocation_id == func_invocation_id)
    return jb->label;
  return 0;
}
