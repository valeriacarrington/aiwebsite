const { app, BrowserWindow } = require("electron");
const { exec } = require("child_process");
const http = require("http");

let mainWindow;
let flaskProcess;

// Очікує, поки Flask-сервер стане доступним
function waitForServer(url, callback) {
  const interval = setInterval(() => {
    http.get(url, (res) => {
      if (res.statusCode === 200) {
        clearInterval(interval);
        callback();
      }
    }).on("error", () => {
      // сервер ще не запущений — просто чекаємо
    });
  }, 500);
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1024,
    height: 800,
    webPreferences: {
      nodeIntegration: false
    }
  });

  mainWindow.loadURL("http://127.0.0.1:5000");

  mainWindow.on("closed", function () {
    mainWindow = null;
  });
}

app.whenReady().then(() => {
  // Запускаємо Flask-сервер з python3
  flaskProcess = exec("python3 app.py", (err, stdout, stderr) => {
    if (err) {
      console.error("❌ Flask error:", err.message);
    }
    if (stderr) {
      console.error("⚠️ Flask stderr:", stderr);
    }
  });

  // Очікуємо, поки Flask буде доступний
  waitForServer("http://127.0.0.1:5000", () => {
    createWindow();
  });
});

app.on("before-quit", () => {
  if (flaskProcess) flaskProcess.kill();
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});
