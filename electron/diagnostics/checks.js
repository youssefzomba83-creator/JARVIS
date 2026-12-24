const fs = require('node:fs');
const path = require('node:path');

function runDiagnostics() {
  const root = process.resourcesPath || path.join(__dirname, '../../..');
  return [
    { name: 'Electron runtime', passed: Boolean(process.versions.electron), detail: process.versions.electron || 'Node.js development runtime' },
    { name: 'Frontend bundle', passed: fs.existsSync(path.join(root, 'frontend/dist/index.html')) || fs.existsSync(path.join(root, '../frontend/dist/index.html')), detail: 'Production renderer files' },
    { name: 'Backend package', passed: fs.existsSync(path.join(root, 'backend/jarvis/api/main.py')) || fs.existsSync(path.join(root, '../backend/jarvis/api/main.py')), detail: 'FastAPI application files' },
  ];
}

module.exports = { runDiagnostics };
