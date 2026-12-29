"""Faceless chess video engine: 1080x1920, 30 fps, H.264 + AAC.

An episode is a dict: {id, tag, fen|pgn_moves, steps[]}. Every move is applied with
python-chess, so the board on screen is always exact.

    python3 engine.py                  # render every episode in episodes.py
    python3 engine.py puzzle_opera     # render one
    python3 engine.py --stills         # one PNG per step, for checking
"""
import io, math, os, subprocess, sys, wave

import cairosvg
import chess
import chess.svg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
# Text and board stay clear of the app buttons and captions on TikTok, Reels and Shorts.
SQ, BX, BY = 106, 116, 515
BOARD = SQ * 8
LIGHT, DARK = (238, 220, 192), (156, 107, 74)
GOLD, WHITE, MUTED = (242, 193, 78), (248, 246, 240), (200, 203, 216)
MOVE_SECONDS = 0.42

ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
MONT = "/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf"


def anton(size):
    return ImageFont.truetype(ANTON, size)


def mont(size, weight="SemiBold"):
    font = ImageFont.truetype(MONT, size)
    font.set_variation_by_name(weight)
    return font


# ---------------------------------------------------------------- static layers
def background():
    top, bottom = np.array([13, 16, 30]), np.array([30, 27, 48])
    ramp = np.linspace(0, 1, H)[:, None]
    column = (top * (1 - ramp) + bottom * ramp).astype(np.uint8)
    img = Image.fromarray(np.repeat(column[:, None, :], W, axis=1), "RGB").convert("RGBA")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([BX - 14, BY - 14, BX + BOARD + 14, BY + BOARD + 14], 18, fill=(58, 40, 30))
    coord = mont(22, "Bold")
    for f in range(8):
        for r in range(8):
            x, y = BX + f * SQ, BY + r * SQ
            light = (f + r) % 2 == 0
            d.rectangle([x, y, x + SQ - 1, y + SQ - 1], fill=LIGHT if light else DARK)
            ink = DARK if light else LIGHT
            if f == 0:
                d.text((x + 6, y + 4), str(8 - r), font=coord, fill=ink)
            if r == 7:
                d.text((x + SQ - 20, y + SQ - 30), "abcdefgh"[f], font=coord, fill=ink)
    return img


def piece_images():
    out = {}
    for colour in (chess.WHITE, chess.BLACK):
        for kind in range(1, 7):
            piece = chess.Piece(kind, colour)
            png = cairosvg.svg2png(bytestring=chess.svg.piece(piece).encode(),
                                   output_width=SQ, output_height=SQ)
            out[piece.symbol()] = Image.open(io.BytesIO(png)).convert("RGBA")
    return out


BG = None
PIECES = None


def centre(square):
    return (BX + chess.square_file(square) * SQ + SQ / 2,
            BY + (7 - chess.square_rank(square)) * SQ + SQ / 2)


def tint(layer, square, colour):
    x, y = centre(square)
    ImageDraw.Draw(layer).rectangle([x - SQ / 2, y - SQ / 2, x + SQ / 2 - 1, y + SQ / 2 - 1], fill=colour)


def arrow(layer, a, b, colour=(46, 190, 110, 215)):
    (x1, y1), (x2, y2) = centre(a), centre(b)
    ang = math.atan2(y2 - y1, x2 - x1)
    ux, uy, px, py = math.cos(ang), math.sin(ang), -math.sin(ang), math.cos(ang)
    head, half, wing = 58, 13, 38
    sx, sy = x1 + ux * 34, y1 + uy * 34
    bx, by = x2 - ux * head, y2 - uy * head
    pts = [(sx + px * half, sy + py * half), (bx + px * half, by + py * half),
           (bx + px * wing, by + py * wing), (x2, y2), (bx - px * wing, by - py * wing),
           (bx - px * half, by - py * half), (sx - px * half, sy - py * half)]
    ImageDraw.Draw(layer).polygon(pts, fill=colour)


def wrap(text, font, width):
    lines = []
    for para in text.split("\n"):
        line = ""
        for word in para.split():
            trial = (line + " " + word).strip()
            if font.getlength(trial) <= width or not line:
                line = trial
            else:
                lines.append(line)
                line = word
        lines.append(line)
    return lines


def fit(text, make, size, width, max_lines):
    while True:
        font = make(size)
        lines = wrap(text, font, width)
        if (len(lines) <= max_lines and all(font.getlength(l) <= width for l in lines)) or size <= 30:
            return font, lines, size
        size -= 4


def text_layer(tag, head, sub, accent, source=None):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    tag_font = mont(34, "ExtraBold")
    tw = tag_font.getlength(tag)
    d.rounded_rectangle([W / 2 - tw / 2 - 30, 196, W / 2 + tw / 2 + 30, 260], 32, fill=GOLD)
    d.text((W / 2, 228), tag, font=tag_font, fill=(20, 18, 28), anchor="mm")
    font, lines, size = fit(head, anton, 96, 900, 2)
    step = int(size * 1.2)
    y = 384 - step * (len(lines) - 1) / 2
    for i, line in enumerate(lines):
        colour = GOLD if (accent and i == len(lines) - 1) else WHITE
        d.text((W / 2, y + i * step), line, font=font, fill=colour, anchor="mm")
    font, lines, size = fit(sub, mont, 44, 860, 3)
    step = int(size * 1.35)
    for i, line in enumerate(lines):
        d.text((W / 2, 1448 + i * step), line, font=font, fill=MUTED, anchor="mm")
    if source:
        small = mont(28, "Medium")
        d.text((W / 2, 1448 + len(lines) * step + 14), source, font=small, fill=(146, 150, 172), anchor="mm")
    return layer


# ---------------------------------------------------------------- frame builder
def compose(board, st, text, anim=None, t=0.0, bar=None):
    img = BG.copy()
    marks = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for sq in st.get("last", ()):
        tint(marks, sq, (255, 214, 60, 105))
    if st.get("check") is not None:
        x, y = centre(st["check"])
        md = ImageDraw.Draw(marks)
        for rad, a in ((56, 80), (46, 110), (34, 130)):
            md.ellipse([x - rad, y - rad, x + rad, y + rad], fill=(235, 40, 40, a))
    img.alpha_composite(marks)

    moving = {}
    if anim:
        move, capture_square, rook = anim
        ease = t * t * (3 - 2 * t)
        moving[move.from_square] = move.to_square
        if rook:
            moving[rook[0]] = rook[1]
    for sq, piece in board.piece_map().items():
        if sq in moving or (anim and sq == anim[1] and t > 0.8):
            continue
        x, y = centre(sq)
        img.alpha_composite(PIECES[piece.symbol()], (int(x - SQ / 2), int(y - SQ / 2)))
    for a, b in moving.items():
        (x1, y1), (x2, y2) = centre(a), centre(b)
        x, y = x1 + (x2 - x1) * ease, y1 + (y2 - y1) * ease
        img.alpha_composite(PIECES[board.piece_at(a).symbol()], (int(x - SQ / 2), int(y - SQ / 2)))

    if not anim:
        over = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(over)
        for name in st.get("dots", ()):
            x, y = centre(chess.parse_square(name))
            od.ellipse([x - 22, y - 22, x + 22, y + 22], fill=(46, 190, 110, 225))
        for a, b in st.get("arrows", ()):
            arrow(over, chess.parse_square(a), chess.parse_square(b))
        img.alpha_composite(over)
    if bar is not None:
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([BX, 1394, BX + BOARD, 1406], 6, fill=(70, 70, 95))
        if bar > 0.01:
            d.rounded_rectangle([BX, 1394, BX + max(12, BOARD * bar), 1406], 6, fill=GOLD)
    img.alpha_composite(text)
    return img.convert("RGB")


def faded(layer, amount):
    if amount >= 1:
        return layer
    out = layer.copy()
    out.putalpha(layer.getchannel("A").point(lambda v: int(v * amount)))
    return out


# ---------------------------------------------------------------- timeline
def starting_board(ep):
    if "start_fen" in ep:  # a real position given as a full FEN
        return chess.Board(ep["start_fen"]), tuple(chess.parse_square(s) for s in ep.get("last", ()))
    if "fen" in ep:
        board = chess.Board(None)
        board.set_board_fen(ep["fen"])
        return board, ()
    board = chess.Board()
    for san in ep["setup"].split():
        board.push_san(san)
    last = board.peek()
    return board, (last.from_square, last.to_square)


def timings(ep):
    """Seconds of hold for each step, stretched so every spoken line finishes before the next."""
    import voice
    steps = ep["steps"]
    holds = [s.get("hold", 0.5) for s in steps]
    starts = [i for i, s in enumerate(steps) if "say" in s]
    for a, b in zip(starts, starts[1:] + [len(steps)]):
        need = len(voice.speak(steps[a]["say"])) / voice.RATE + 0.35
        have = sum(holds[i] + (MOVE_SECONDS if "move" in steps[i] else 0) for i in range(a, b))
        if need > have:
            holds[b - 1] += need - have
    return holds


def frames(ep, events, stills=False):
    """Yield RGB frame bytes (or (index, image) for stills) and record sound events."""
    board, last = starting_board(ep)
    legal = "setup" in ep or "start_fen" in ep
    state = {"last": last}
    head = sub = None
    text = None
    accent = False
    n = 0
    holds = None if stills else timings(ep)
    for index, step in enumerate(ep["steps"]):
        new_text = (step.get("head", head), step.get("sub", sub), step.get("accent", accent))
        changed = new_text != (head, sub, accent) and n > 0
        head, sub, accent = new_text
        source = ep.get("source") if index >= len(ep["steps"]) - 2 else None
        text = text_layer(ep["tag"], head, sub, accent, source)
        if "say" in step and not stills:
            events.append((n / FPS + 0.08, ("voice", step["say"])))

        anim = None
        if "move" in step:
            if legal:
                move = board.parse_san(step["move"])          # legal moves only
            else:
                move = chess.Move.from_uci(step["move"])      # diagram demo
            capture = move.to_square if board.piece_at(move.to_square) else None
            rook = None
            if legal and board.is_castling(move):
                r = chess.square_rank(move.from_square)
                kingside = chess.square_file(move.to_square) == 6
                rook = (chess.square(7 if kingside else 0, r), chess.square(5 if kingside else 3, r))
            anim = (move, capture, rook)

        state = {**state, "arrows": step.get("arrows", ()), "dots": step.get("dots", ())}
        total = 0
        if anim:
            total = int(MOVE_SECONDS * FPS)
            if not stills:
                for i in range(total):
                    img = compose(board, {"last": state.get("last", ())}, faded(text, min(1, (i + 1) / 6) if changed else 1),
                                  anim, (i + 1) / total)
                    yield img.tobytes()
                    n += 1
                changed = False
            move = anim[0]
            if legal:
                board.push(move)
            else:  # diagram demo: keep the piece's colour
                board.set_piece_at(move.to_square, board.remove_piece_at(move.from_square))
            events.append((n / FPS, "capture" if anim[1] is not None else "move"))
            state["last"] = (move.from_square, move.to_square) if legal else ()
            state["check"] = board.king(board.turn) if (legal and board.is_check()) else None
            if legal and board.is_checkmate():
                events.append((n / FPS + 0.05, "mate"))

        if step.get("sound"):
            events.append((n / FPS, step["sound"]))
        hold = int(round((step.get("hold", 0.5) if stills else holds[index]) * FPS))
        if stills:
            yield index, compose(board, state, text, bar=0.6 if step.get("countdown") else None)
            continue
        cache = {}
        for i in range(hold):
            alpha = min(1, (i + 1) / 6) if changed else 1
            bar = None
            if step.get("countdown"):
                bar = 1 - i / hold
                if i % FPS == 0:
                    events.append((n / FPS, "tick"))
            key = (alpha, None if bar is None else int(bar * BOARD))
            if key not in cache:
                cache = {key: compose(board, state, faded(text, alpha), bar=bar).tobytes()}
            yield cache[key]
            n += 1


# ---------------------------------------------------------------- sound (all synthesised)
RATE = 44100


def tone(freq, seconds, decay, level):
    t = np.arange(int(RATE * seconds)) / RATE
    return level * np.sin(2 * np.pi * freq * t) * np.exp(-t * decay) * np.minimum(1, t * 400)


def knock(level, rng):
    t = np.arange(int(RATE * 0.12)) / RATE
    noise = np.convolve(rng.standard_normal(t.size), np.ones(10) / 10, "same")
    return level * (noise * np.exp(-t * 90) * 1.4 + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 45))


def voice_track(events, seconds, path):
    import voice
    mix = np.zeros(int(voice.RATE * seconds))
    for when, kind in events:
        if isinstance(kind, tuple):
            clip = voice.speak(kind[1])
            start = int(when * voice.RATE)
            end = min(mix.size, start + clip.size)
            mix[start:end] += clip[: end - start]
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(voice.RATE)
        f.writeframes((np.clip(mix, -1, 1) * 32000).astype(np.int16).tobytes())


def soundtrack(events, seconds, path):
    rng = np.random.default_rng(7)
    mix = np.zeros(int(RATE * seconds) + RATE)
    chords = [(110.0, 164.8, 220.0, 261.6), (87.3, 130.8, 174.6, 220.0),
              (98.0, 146.8, 196.0, 246.9), (82.4, 123.5, 164.8, 196.0)]
    span, at = 6.0, 0
    while at * span < seconds:
        t = np.arange(int(RATE * span)) / RATE
        env = np.sin(np.pi * t / span) ** 0.6
        pad = sum(np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 1.004 * t) for f in chords[at % 4])
        start = int(at * span * RATE)
        end = min(mix.size, start + t.size)
        mix[start:end] += (0.009 * env * pad)[: end - start]
        at += 1
    for when, kind in events:
        if isinstance(kind, tuple):
            continue
        if kind == "move":
            clip = knock(0.55, rng)
        elif kind == "capture":
            clip = knock(0.8, rng)
            second = np.concatenate([np.zeros(int(RATE * 0.05)), knock(0.5, rng)])
            clip = np.pad(clip, (0, second.size - clip.size)) + second
        elif kind == "tick":
            clip = tone(1250, 0.07, 60, 0.22)
        elif kind == "mate":
            clip = tone(55, 1.2, 3.5, 0.5) + tone(523.3, 1.2, 3, 0.16) + tone(784, 1.2, 3, 0.12)
        else:  # chime
            clip = tone(659.3, 0.9, 4.5, 0.14) + tone(987.8, 0.9, 5, 0.09)
        start = int(when * RATE)
        end = min(mix.size, start + clip.size)
        mix[start:end] += clip[: end - start]
    mix = mix[: int(RATE * seconds)]
    fade = int(RATE * 0.8)
    mix[-fade:] *= np.linspace(1, 0, fade)
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((np.clip(mix, -1, 1) * 32000).astype(np.int16).tobytes())


def render(ep, outdir="out"):
    os.makedirs(outdir, exist_ok=True)
    silent = f"{outdir}/{ep['id']}.video.mp4"
    wav = f"{outdir}/{ep['id']}.wav"
    final = f"{outdir}/{ep['id']}.mp4"
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
         "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    events, count = [], 0
    for raw in frames(ep, events):
        proc.stdin.write(raw)
        count += 1
    proc.stdin.close()
    if proc.wait():
        raise SystemExit("ffmpeg failed")
    soundtrack(events, count / FPS, wav)
    spoken = f"{outdir}/{ep['id']}.voice.wav"
    voice_track(events, count / FPS, spoken)
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-i", spoken, "-filter_complex",
         "[1:a]volume=0.6[fx];[2:a]aresample=44100[v];[fx][v]amix=inputs=2:normalize=0,"
         "loudnorm=I=-15:TP=-1.5:LRA=11[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy",
         "-ar", "44100", "-c:a", "aac", "-b:a", "160k",
         "-movflags", "+faststart", "-shortest", final + ".tmp.mp4"], check=True)
    os.replace(final + ".tmp.mp4", final)
    os.remove(silent)
    os.remove(wav)
    os.remove(spoken)
    print(f"{final}: {count / FPS:.1f}s")


def main():
    global BG, PIECES
    from episodes import EPISODES
    BG, PIECES = background(), piece_images()
    args = [a for a in sys.argv[1:] if a != "--stills"]
    chosen = [e for e in EPISODES if not args or e["id"] in args]
    if "--stills" in sys.argv:
        os.makedirs("stills", exist_ok=True)
        for ep in chosen:
            for index, img in frames(ep, [], stills=True):
                img.save(f"stills/{ep['id']}_{index:02d}.png")
        return
    for ep in chosen:
        render(ep)


if __name__ == "__main__":
    main()
