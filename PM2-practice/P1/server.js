const express = require("express");
const app = express();
const PORT = process.env.PORT || 3005;

app.get("/", (req, res) => {
    res.json({
        message: "PM2 practice API",
        pid: process.pid,
        uptime: process.uptime(),
        environment: process.env.NODE_ENV
    });
});

app.get("/crash", (req, res) => {
    res.send("Crashing...");
    setTimeout(() => {
        throw new Error("Intentional crash");
    }, 100);
});

app.get("/health", (req, res) => {
    res.json({
        status: "healthy",
        pid: process.pid
    });
});
setTimeout(() => {
    console.log("💥Crashing application...");
    process.exit(1);
}, 5000);
app.listen(PORT, () => {
    console.log(`My node Server running on port ${PORT}`);
});