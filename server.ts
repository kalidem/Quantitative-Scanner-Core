import express from "express";
import path from "path";
import http from "http";
import { createServer as createViteServer } from "vite";
import { spawn, ChildProcess } from "child_process";

const app = express();
const PORT = 3000;
let pythonProcess: ChildProcess | null = null;

// Helper to spawn Python FastAPI Backend
function startPythonBackend() {
  console.log("[Fullstack Boot] Launching Python FastAPI background worker on port 8000...");
  
  // Try calling python or python3
  const pythonCmd = process.platform === "win32" ? "python" : "python3";
  
  pythonProcess = spawn(
    pythonCmd,
    ["-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"],
    {
      stdio: "inherit",
      shell: true,
      env: { ...process.env, PYTHONUNBUFFERED: "1" }
    }
  );

  pythonProcess.on("error", (err) => {
    console.error("[Fullstack Boot] Failed to spawn Python process:", err);
  });

  pythonProcess.on("exit", (code, signal) => {
    console.log(`[Fullstack Boot] Python backend exited with code ${code} and signal ${signal}`);
  });
}

// Start the Python process
startPythonBackend();

// API routing proxy to Python FastAPI
app.all("/api/*", (req, res) => {
  const pythonTargetUrl = `http://127.0.0.1:8000${req.url || req.originalUrl}`;
  const parsed = new URL(pythonTargetUrl);

  // Strip host/Host headers to prevent routing loops back to external Cloud Run ingress templates
  const headers = { ...req.headers };
  delete headers.host;
  delete headers.Host;

  const proxyReq = http.request(
    {
      hostname: parsed.hostname,
      port: parsed.port,
      path: parsed.pathname + parsed.search,
      method: req.method,
      headers: headers,
    },
    (proxyRes) => {
      res.writeHead(proxyRes.statusCode || 200, proxyRes.headers);
      proxyRes.pipe(res);
    }
  );

  proxyReq.on("error", (err) => {
    console.error("[Proxy Error] FastAPI backend is unreachable:", err.message);
    res.status(502).json({
      error: "Bad Gateway",
      message: "The quantitative analysis background worker is currently spinning up. Please try again shortly.",
    });
  });

  req.pipe(proxyReq);
});

// Setup Vite Dev server or Production Static serving
async function setupFrontend() {
  if (process.env.NODE_ENV !== "production") {
    console.log("[Fullstack Boot] Initializing Vite middleware in development...");
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: "spa",
    });
    app.use(vite.middlewares);
  } else {
    console.log("[Fullstack Boot] Registering production static assets...");
    const distPath = path.join(process.cwd(), "dist");
    app.use(express.static(distPath));
    app.get("*", (req, res) => {
      res.sendFile(path.join(distPath, "index.html"));
    });
  }

  app.listen(PORT, "0.0.0.0", () => {
    console.log(`[Fullstack Boot] Multi-Agent system dashboard running on http://localhost:${PORT}`);
  });
}

setupFrontend();

// Graceful cleanup on server shut down
process.on("SIGINT", () => {
  if (pythonProcess) {
    console.log("[Fullstack Shut] Terminating Python workforce gracefully...");
    pythonProcess.kill("SIGTERM");
  }
  process.exit();
});
