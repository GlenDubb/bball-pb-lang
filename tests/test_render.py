from pathlib import Path

import cv2 as cv
from PIL import Image

from bballpb.cli import main
from bballpb.court import IMAGE_H, IMAGE_W

FIXTURE = Path(__file__).parent / 'fixtures' / 'three_phase.play'


def test_static_pngs(tmp_path):
    assert main([str(FIXTURE), '-o', str(tmp_path)]) == 0
    pngs = sorted(p.name for p in tmp_path.glob('*.png'))
    assert pngs == ['three_phase_s1.png', 'three_phase_s2.png', 'three_phase_s3.png']
    assert cv.imread(str(tmp_path / 'three_phase_s1.png')).shape == (IMAGE_H, IMAGE_W, 3)


def test_gif_and_mp4_cover_all_phases(tmp_path):
    assert main([str(FIXTURE), '-o', str(tmp_path), '-g', '-v', '-f', '4', '--scale', '0.25']) == 0
    gif = Image.open(tmp_path / 'three_phase.gif')
    # PIL folds the held final frame into the last one, extending its duration
    assert gif.n_frames == 3 * 4
    video = cv.VideoCapture(str(tmp_path / 'three_phase.mp4'))
    frames = int(video.get(cv.CAP_PROP_FRAME_COUNT))
    video.release()
    assert frames > 3 * 4


def test_bad_play_returns_error(tmp_path):
    bad = tmp_path / 'bad.play'
    bad.write_text('s1\to1\tfly\tX11\t[P11]\t100\n')
    assert main([str(bad), '-o', str(tmp_path)]) == 1
