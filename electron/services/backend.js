const { spawn } = require('node:child_process');
const net = require('node:net');
const path = require('node:path');
const fs = require('node:fs');
const os = require('node:os');
const crypto = require('node:crypto');

function availablePort() {
  return new Promise((resolve, reject) => {
    const server = net.createServer();
    server.unref();
    server.on('error', reject);
    server.listen(0, '127.0.0.1', () => {
      const address = server.address();
      const port = address.port;
      server.close(() => resolve(port));
    });
  });
}

function dataDirectory() {
  if (process.env.JARVIS_DATA_DIR) return process.env.JARVIS_DATA_DIR;
  if (process.platform === 'win32') {
    return path.join(process.env.LOCALAPPDATA || path.join(os.homedir(), 'AppData', 'Local'), 'JARVIS');
  }
  return path.join(os.homedir(), '.local', 'share', 'JARVIS');
}

class BackendService {
  constructor() {
    this.process = null;
    this.port = null;
    this.token = null;
    this.output = '';
  }

  async start() {
    if (this.process) return this.url();
    this.port = process.env.JARVIS_DEV ? 8765 : await availablePort();
    this.token = crypto.randomBytes(32).toString('hex');
    const root = process.defaultApp || process.env.JARVIS_DEV
      ? path.join(__dirname, '../..')
      : (process.resourcesPath || path.join(__dirname, '../..'));
    const bundled = path.join(root, 'backend', 'runtime', 'jarvis-backend.exe');
    const useBundled = process.platform === 'win32' && fs.existsSync(bundled);
    const python = process.env.JARVIS_PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
    const args = useBundled
      ? ['--host', '127.0.0.1', '--port', String(this.port)]
      : ['-m', 'uvicorn', 'jarvis.api.main:app', '--app-dir', path.join(root, 'backend'), '--host', '127.0.0.1', '--port', String(this.port), '--log-level', 'warning'];
    const command = useBundled ? bundled : python;
    const options = {
      cwd: root,
      env: {
        ...process.env,
        JARVIS_AUTH_TOKEN: this.token,
        JARVIS_DATA_DIR: dataDirectory(),
        PYTHONUNBUFFERED: '1',
      },
      stdio: ['ignore', 'pipe', 'pipe'],
      windowsHide: true,
    };
    this.output = '';
    this.process = spawn(command, args, options);
    this.process.stdout.on('data', (chunk) => { this.output = (this.output + chunk.toString()).slice(-12000); });
    this.process.stderr.on('data', (chunk) => { this.output = (this.output + chunk.toString()).slice(-12000); });
    this.process.on('exit', () => { this.process = null; });
    await this.waitForHealth();
    return this.url();
  }

  url() {
    return `http://127.0.0.1:${this.port}`;
  }

  async waitForHealth() {
    const deadline = Date.now() + 45000;
    let lastError = 'Backend did not start';
    while (Date.now() < deadline) {
      if (!this.process) throw new Error(`Backend process exited. ${this.output}`);
      try {
        const response = await fetch(`${this.url()}/api/health`, { signal: AbortSignal.timeout(1500) });
        if (response.ok) return;
      } catch (error) {
        lastError = error.message;
      }
      await new Promise((resolve) => setTimeout(resolve, 250));
    }
    throw new Error(`Backend health check timed out: ${lastError}. ${this.output}`);
  }

  async stop() {
    if (!this.process) return;
    const child = this.process;
    this.process = null;
    if (process.platform === 'win32') {
      spawn('taskkill', ['/pid', String(child.pid), '/T', '/F'], { windowsHide: true, stdio: 'ignore' });
    } else {
      child.kill('SIGTERM');
    }
    await new Promise((resolve) => setTimeout(resolve, 300));
  }
}

module.exports = { BackendService };
