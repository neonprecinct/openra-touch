// Generated: forces the wasm interp-to-native trampolines for every OpenGL delegate signature.
// These imports are never called; OpenGL functions are bound via SDL_GL_GetProcAddress.
using System.Runtime.InteropServices;

namespace OpenRA.Web
{
	static class GLSignatureStubs
	{
		[DllImport("soft_oal", EntryPoint = "np_sig_i")]
		public static extern int Sig_i();

		[DllImport("soft_oal", EntryPoint = "np_sig_ii")]
		public static extern int Sig_ii(int a0);

		[DllImport("soft_oal", EntryPoint = "np_sig_iii")]
		public static extern int Sig_iii(int a0, int a1);

		[DllImport("soft_oal", EntryPoint = "np_sig_v")]
		public static extern void Sig_v();

		[DllImport("soft_oal", EntryPoint = "np_sig_vffff")]
		public static extern void Sig_vffff(float a0, float a1, float a2, float a3);

		[DllImport("soft_oal", EntryPoint = "np_sig_vi")]
		public static extern void Sig_vi(int a0);

		[DllImport("soft_oal", EntryPoint = "np_sig_vif")]
		public static extern void Sig_vif(int a0, float a1);

		[DllImport("soft_oal", EntryPoint = "np_sig_viff")]
		public static extern void Sig_viff(int a0, float a1, float a2);

		[DllImport("soft_oal", EntryPoint = "np_sig_vifff")]
		public static extern void Sig_vifff(int a0, float a1, float a2, float a3);

		[DllImport("soft_oal", EntryPoint = "np_sig_vii")]
		public static extern void Sig_vii(int a0, int a1);

		[DllImport("soft_oal", EntryPoint = "np_sig_viif")]
		public static extern void Sig_viif(int a0, int a1, float a2);

		[DllImport("soft_oal", EntryPoint = "np_sig_viii")]
		public static extern void Sig_viii(int a0, int a1, int a2);

		[DllImport("soft_oal", EntryPoint = "np_sig_viiii")]
		public static extern void Sig_viiii(int a0, int a1, int a2, int a3);

		[DllImport("soft_oal", EntryPoint = "np_sig_viiiii")]
		public static extern void Sig_viiiii(int a0, int a1, int a2, int a3, int a4);

		[DllImport("soft_oal", EntryPoint = "np_sig_viiiiii")]
		public static extern void Sig_viiiiii(int a0, int a1, int a2, int a3, int a4, int a5);

		[DllImport("soft_oal", EntryPoint = "np_sig_viiiiiii")]
		public static extern void Sig_viiiiiii(int a0, int a1, int a2, int a3, int a4, int a5, int a6);

		[DllImport("soft_oal", EntryPoint = "np_sig_viiiiiiii")]
		public static extern void Sig_viiiiiiii(int a0, int a1, int a2, int a3, int a4, int a5, int a6, int a7);

		[DllImport("soft_oal", EntryPoint = "np_sig_viiiiiiiii")]
		public static extern void Sig_viiiiiiiii(int a0, int a1, int a2, int a3, int a4, int a5, int a6, int a7, int a8);

		[DllImport("soft_oal", EntryPoint = "np_sig_iiii")]
		public static extern int Sig_iiii(int a0, int a1, int a2);

		[DllImport("soft_oal", EntryPoint = "np_sig_viffff")]
		public static extern void Sig_viffff(int a0, float a1, float a2, float a3, float a4);

		[DllImport("soft_oal", EntryPoint = "np_sig_viiff")]
		public static extern void Sig_viiff(int a0, int a1, float a2, float a3);

		[DllImport("soft_oal", EntryPoint = "np_sig_viifff")]
		public static extern void Sig_viifff(int a0, int a1, float a2, float a3, float a4);

		[DllImport("soft_oal", EntryPoint = "np_sig_viiif")]
		public static extern void Sig_viiif(int a0, int a1, int a2, float a3);

		[DllImport("soft_oal", EntryPoint = "np_sig_viiiiiiiiii")]
		public static extern void Sig_viiiiiiiiii(int a0, int a1, int a2, int a3, int a4, int a5, int a6, int a7, int a8, int a9);

		// Variants with a leading pointer argument cover delegate invokes that pass an extra target argument.
		public static void Touch()
		{
			Sig_i();
			Sig_ii(0);
			Sig_iii(0, 0);
			Sig_v();
			Sig_vffff(0f, 0f, 0f, 0f);
			Sig_vi(0);
			Sig_vif(0, 0f);
			Sig_viff(0, 0f, 0f);
			Sig_vifff(0, 0f, 0f, 0f);
			Sig_vii(0, 0);
			Sig_viif(0, 0, 0f);
			Sig_viii(0, 0, 0);
			Sig_viiii(0, 0, 0, 0);
			Sig_viiiii(0, 0, 0, 0, 0);
			Sig_viiiiii(0, 0, 0, 0, 0, 0);
			Sig_viiiiiii(0, 0, 0, 0, 0, 0, 0);
			Sig_viiiiiiii(0, 0, 0, 0, 0, 0, 0, 0);
			Sig_viiiiiiiii(0, 0, 0, 0, 0, 0, 0, 0, 0);
			Sig_iiii(0, 0, 0);
			Sig_viffff(0, 0f, 0f, 0f, 0f);
			Sig_viiff(0, 0, 0f, 0f);
			Sig_viifff(0, 0, 0f, 0f, 0f);
			Sig_viiif(0, 0, 0, 0f);
			Sig_viiiiiiiiii(0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
		}
	}
}
