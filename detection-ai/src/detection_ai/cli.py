import argparse
import asyncio
import logging
import sys

from .pipeline import DetectionPipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(
        description="CV event detection for JolGSM (drowsiness & distraction)",
    )
    parser.add_argument(
        "--session-id",
        type=str,
        default="",
        help="Session ID for backend reporting",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Demo mode (no backend connection, console output only)",
    )

    args = parser.parse_args()

    logger.info(f"Starting detection pipeline (session_id={args.session_id}, demo={args.demo})")

    pipeline = DetectionPipeline(session_id=args.session_id, demo=args.demo)

    try:
        asyncio.run(pipeline.run())
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Error: {str(e)}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
