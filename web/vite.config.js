// in development the page's data comes from the local server: python -m instar.serve
export default { server: { proxy: { '/api': 'http://127.0.0.1:5331' } } };
