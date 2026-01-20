"""
Entry point for running Sentinel as a module
"""
from .cli import main
import asyncio

if __name__ == "__main__":
    asyncio.run(main())
