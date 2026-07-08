"""Voice2Cursor - Main entry point."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from loguru import logger
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer

from src.application.services.dependency_container import DependencyContainer
from src.ui.windows.main_window import MainWindow


def setup_logging() -> None:
    """Configure application logging."""
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)

    logger.remove()  # Remove default handler

    # Console output — only if stderr exists (not in --windowed exe mode)
    if sys.stderr is not None:
        logger.add(
            sys.stderr,
            level="INFO",
            format="<green>{time:HH:mm:ss}</green> | <level>{level:8}</level> | {message}",
        )

    # File output
    logger.add(
        "logs/voice2cursor_{time:YYYY-MM-DD}.log",
        level="DEBUG",
        rotation="10 MB",
        retention="7 days",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level:8} | {name}:{function}:{line} | {message}",
    )


def run_async_loop(loop: asyncio.AbstractEventLoop) -> None:
    """Process async tasks from Qt event loop."""
    loop.stop()
    loop.run_forever()


def main() -> None:
    """Application entry point."""
    setup_logging()
    logger.info("=" * 50)
    logger.info("Voice2Cursor starting...")
    logger.info("=" * 50)

    # Create Qt application
    app = QApplication(sys.argv)
    app.setApplicationName("Voice2Cursor")
    app.setOrganizationName("Voice2Cursor")
    app.setQuitOnLastWindowClosed(False)  # Keep running in tray

    # Create async event loop
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    # Build dependencies
    container = DependencyContainer()
    controller = container.build()

    # Initialize controller
    loop.run_until_complete(controller.initialize())

    # Create main window
    window = MainWindow(controller=controller, event_bus=container.event_bus)
    window.show()

    # Bridge async and Qt event loops
    timer = QTimer()
    timer.timeout.connect(lambda: run_async_loop(loop))
    timer.start(10)  # Process async tasks every 10ms

    logger.info("Application ready")

    # Run Qt event loop
    exit_code = app.exec()

    # Cleanup
    logger.info("Shutting down...")
    loop.run_until_complete(controller.shutdown())
    loop.close()

    logger.info("Goodbye!")
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
