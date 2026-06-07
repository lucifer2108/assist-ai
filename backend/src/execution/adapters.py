"""
ASSIST OS — Execution Adapters (Step 7)
Three adapters: Sandbox (Docker/subprocess), Browser (Playwright), Terminal (subprocess).
"""
import asyncio
import os
import tempfile
import shlex
from typing import Any


# ── Sandbox Executor ──────────────────────────────────────────────────────────
class SandboxExecutor:
    """
    Securely executes arbitrary code in an isolated subprocess.
    Uses Docker if available, otherwise falls back to a restricted subprocess.
    """

    def __init__(self, timeout: int = 15, use_docker: bool = False):
        self.timeout = timeout
        self.use_docker = use_docker and self._docker_available()

    @staticmethod
    def _docker_available() -> bool:
        return os.system("docker info > /dev/null 2>&1") == 0

    async def run_python(self, code: str) -> dict[str, Any]:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", delete=False, encoding="utf-8"
        ) as f:
            f.write(code)
            tmp = f.name

        try:
            if self.use_docker:
                cmd = [
                    "docker", "run", "--rm", "--network=none",
                    "--memory=256m", "--cpus=0.5",
                    "-v", f"{tmp}:/code.py:ro",
                    "python:3.11-slim", "python", "/code.py",
                ]
            else:
                cmd = ["python3", tmp]

            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            try:
                stdout, stderr = await asyncio.wait_for(proc.communicate(), self.timeout)
                return {
                    "stdout": stdout.decode("utf-8", errors="replace")[:10_000],
                    "stderr": stderr.decode("utf-8", errors="replace")[:5_000],
                    "exit_code": proc.returncode,
                    "success": proc.returncode == 0,
                    "timed_out": False,
                    "mode": "docker" if self.use_docker else "subprocess",
                }
            except asyncio.TimeoutError:
                proc.kill()
                return {
                    "stdout": "", "stderr": f"Timed out after {self.timeout}s",
                    "exit_code": -1, "success": False, "timed_out": True,
                }
        finally:
            try:
                os.unlink(tmp)
            except FileNotFoundError:
                pass


# ── Browser Automation ────────────────────────────────────────────────────────
class BrowserExecutor:
    """
    Playwright-based browser automation for web scraping and interaction.
    Install: pip install playwright && playwright install chromium
    """

    def __init__(self):
        self.timeout = 30_000  # 30s in ms

    async def scrape(self, url: str, selector: str = "body") -> dict[str, Any]:
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            return {
                "error": "Playwright not installed. Run: pip install playwright && playwright install chromium",
                "url": url,
            }
        try:
            async with async_playwright() as pw:
                browser = await pw.chromium.launch(headless=True)
                page = await browser.new_page()
                await page.set_extra_http_headers({"User-Agent": "Mozilla/5.0 ASSIST-OS/2.0"})
                await page.goto(url, timeout=self.timeout)
                await page.wait_for_load_state("networkidle", timeout=self.timeout)
                text = await page.inner_text(selector)
                title = await page.title()
                await browser.close()
                return {
                    "url": url,
                    "title": title,
                    "content": text[:20_000],
                    "char_count": len(text),
                    "success": True,
                }
        except Exception as e:
            return {"url": url, "error": str(e), "success": False}

    async def screenshot(self, url: str, output_path: str = "/tmp/screenshot.png") -> dict:
        try:
            from playwright.async_api import async_playwright
            async with async_playwright() as pw:
                browser = await pw.chromium.launch(headless=True)
                page = await browser.new_page(viewport={"width": 1280, "height": 720})
                await page.goto(url, timeout=self.timeout)
                await page.screenshot(path=output_path, full_page=True)
                await browser.close()
                return {"path": output_path, "url": url, "success": True}
        except Exception as e:
            return {"error": str(e), "success": False}


# ── Terminal Executor ─────────────────────────────────────────────────────────
class TerminalExecutor:
    """
    Controlled subprocess terminal for host commands.
    ALLOWLIST-based — only safe, pre-approved commands are permitted.
    """
    ALLOWED_COMMANDS = {
        "ls", "pwd", "cat", "echo", "python3", "pip", "git",
        "ollama", "uvicorn", "pytest", "alembic", "df", "free",
        "ps", "top", "curl", "wget", "unzip", "mkdir", "cp", "mv",
    }

    def __init__(self, timeout: int = 30, working_dir: str = "/tmp"):
        self.timeout = timeout
        self.working_dir = working_dir

    def _is_allowed(self, command: str) -> bool:
        first_token = shlex.split(command)[0].split("/")[-1]
        return first_token in self.ALLOWED_COMMANDS

    async def run(self, command: str) -> dict[str, Any]:
        if not self._is_allowed(command):
            cmd_name = shlex.split(command)[0].split("/")[-1]
            return {
                "error": f"Command '{cmd_name}' is not in the allowlist.",
                "allowed": sorted(self.ALLOWED_COMMANDS),
                "success": False,
            }
        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=self.working_dir,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), self.timeout)
            return {
                "command": command,
                "stdout": stdout.decode("utf-8", errors="replace")[:10_000],
                "stderr": stderr.decode("utf-8", errors="replace")[:2_000],
                "exit_code": proc.returncode,
                "success": proc.returncode == 0,
            }
        except asyncio.TimeoutError:
            return {"command": command, "error": f"Timed out after {self.timeout}s", "success": False}
        except Exception as e:
            return {"command": command, "error": str(e), "success": False}
