const { createProxyMiddleware } = require('http-proxy-middleware');

module.exports = function(app) {
  // 只代理 /api 开头的请求到后端
  // Webpack HMR 相关的请求（.hot-update.json, .hot-update.js 等）不会被匹配，由 webpack-dev-server 处理
  app.use(
    '/api',
    createProxyMiddleware({
      target: 'http://localhost:7880',
      changeOrigin: true,
      // 只代理 /api 开头的请求，HMR 请求不会被匹配到这里
      pathRewrite: {
        '^/api': '/api', // 保持路径不变
      },
      logLevel: 'info',
      onProxyReq: (proxyReq, req, res) => {
        // 可选：记录代理请求
        // console.log(`[Proxy] ${req.method} ${req.url} -> ${proxyReq.path}`);
      },
      onError: (err, req, res) => {
        console.error('[Proxy Error]', err.message);
        if (!res.headersSent) {
          res.status(500).json({ error: '代理请求失败' });
        }
      }
    })
  );
};

