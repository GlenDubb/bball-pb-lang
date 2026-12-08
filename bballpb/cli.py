"""Command line entry point."""

import argparse
import os
import sys

import cv2 as cv
from loguru import logger

from . import config
from .court import Court
from .output import write_animation
from .parser import PlaybookParser
from .render import Renderer
from .timeline import Timeline


def parse_arguments(argv=None):
    parser = argparse.ArgumentParser(
        description='Render basketball plays written in the .play language.',
        epilog='With no output flags, a PNG diagram is written for each phase.')
    parser.add_argument('playbook_file', nargs='?', help='Path to the .play file')
    parser.add_argument('--playbook', '-p', help='Path to the .play file (same as the positional argument)')
    parser.add_argument('--out', '-o', default='output', help='Output directory (default: output)')
    parser.add_argument('--gif', '-g', action='store_true', help='Write an animated GIF')
    parser.add_argument('--video', '-v', action='store_true', help='Write an MP4 video')
    parser.add_argument('--png', '-s', action='store_true', help='Write a PNG diagram for each phase')
    parser.add_argument('--animate', '-a', action='store_true', help='Also save every animation frame as a PNG')
    parser.add_argument('--frames', '-f', type=int, default=config.FRAMES_PER_PHASE,
                        help=f'Animation frames per phase (default: {config.FRAMES_PER_PHASE})')
    parser.add_argument('--scale', type=float, default=1.0,
                        help='Scale factor for GIF/MP4 output, e.g. 0.5 for half size (default: 1.0)')
    parser.add_argument('--court', action='store_true', help='Write the blank court image')
    parser.add_argument('--check', action='store_true', help='Only validate the play file')
    parser.add_argument('--verbose', action='store_true', help='Show debug logging')
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_arguments(argv)
    logger.remove()
    logger.add(sys.stderr, level='DEBUG' if args.verbose else 'INFO')

    playbook = args.playbook_file or args.playbook
    court = Court()
    os.makedirs(args.out, exist_ok=True)

    if args.court:
        path = os.path.join(args.out, 'court.png')
        cv.imwrite(path, court.image)
        logger.info(f"Wrote {path}")

    if not playbook:
        if not args.court:
            logger.error("No playbook file given. Usage: python bball-pb-lang.py plays/highlow.play --gif")
            return 2
        return 0

    parser = PlaybookParser()
    plays = parser.parse_file(playbook)
    if plays is None:
        logger.error(f"Errors found in {playbook}:")
        for error in parser.get_errors():
            logger.error(f"  {error}")
        return 1
    logger.info(f"Parsed {playbook}: {len(plays)} phases, "
                f"{len({e for p in plays.values() for e in p})} players/balls")

    timeline = Timeline(plays, court)
    if args.check:
        return 0

    renderer = Renderer(court, timeline)
    stem = os.path.join(args.out, os.path.splitext(os.path.basename(playbook))[0])
    wants_animation = args.gif or args.video or args.animate

    if args.png or not wants_animation:
        for i, plan in enumerate(timeline.phases):
            path = f"{stem}_{plan.label}.png"
            cv.imwrite(path, renderer.static(i))
            logger.info(f"Wrote {path}")

    if wants_animation:
        write_animation(renderer.frames(max(2, args.frames)),
                        gif_path=f"{stem}.gif" if args.gif else None,
                        mp4_path=f"{stem}.mp4" if args.video else None,
                        frames_dir=f"{stem}_frames" if args.animate else None,
                        scale=args.scale)
    return 0
