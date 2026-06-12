const { defineConfig } = require("@vue/cli-service")
const apiTarget = process.env.VUE_APP_BASE_API || "http://127.0.0.1:5001"

module.exports = defineConfig({
    transpileDependencies: true,
    publicPath: "/",
    productionSourceMap: false,

    devServer: {
        port: Number(process.env.VUE_APP_DEV_PORT || 8080),
        open: true,
        host: process.env.VUE_APP_DEV_HOST || "127.0.0.1",
        historyApiFallback: true,
        allowedHosts: 'all',

        proxy: {
            "^/api": {
                target: apiTarget,
                changeOrigin: true,
                ws: false,
                secure: false,
            },
        },
    },
})
