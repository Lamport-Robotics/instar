// in development the page's data comes from the local server: python -m instar.serve
// the simulation page reads the walk and its model from trained/, one folder up, and runs MuJoCo as it ships
export default {
  server: { proxy: { '/api': 'http://127.0.0.1:5331' }, fs: { allow: ['..'] } },
  optimizeDeps: { exclude: ['@mujoco/mujoco'] },
  build: { target: 'es2022', chunkSizeWarningLimit: 1200 },
};
