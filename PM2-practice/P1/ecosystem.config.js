module.exports = {
    apps: [
        {
            name: "my-node-api",
            script: "./server.js",

            env: {
                NODE_ENV: "development",
                PORT: 3000
            },

            env_production: {
                NODE_ENV: "production",
                PORT: 4000
            }
        }
    ]
};