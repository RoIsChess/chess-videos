"""Episode scripts. Add a dict here to add a day to the series."""

OPERA = ("e4 e5 Nf3 d6 d4 Bg4 dxe5 Bxf3 Qxf3 dxe5 Bc4 Nf6 Qb3 Qe7 Nc3 c6 Bg5 b5 Nxb5 cxb5 "
         "Bxb5+ Nbd7 O-O-O Rd8 Rxd7 Rxd7 Rd1 Qe6 Bxd7+ Nxd7")

HASTINGS = ("e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d4 exd4 cxd4 Bb4+ Nc3 d5 exd5 Nxd5 O-O Be6 Bg5 Be7 "
            "Bxd5 Bxd5 Nxd5 Qxd5 Bxe7 Nxe7 Re1 f6 Qe2 Qd7 Rac1 c6 d5 cxd5 Nd4 Kf7 Ne6 Rhc8 "
            "Qg4 g6 Ng5+ Ke8")

EPISODES = [
    {
        "id": "puzzle_opera",
        "tag": "DAILY CHESS PUZZLE",
        "mate_in": 2,
        "setup": OPERA,
        "steps": [
            {"head": "WHITE TO MOVE\nMATE IN 2", "accent": True,
             "sub": "Paul Morphy found it in 1858. Can you?", "hold": 2.8},
            {"head": "PAUSE AND\nFIND IT", "sub": "Clue: be ready to give up your biggest piece.",
             "countdown": True, "hold": 7},
            {"move": "Qb8+", "head": "QUEEN\nSACRIFICE!", "sub": "Qb8+ leaves Black only one legal move.",
             "arrows": [("d7", "b8")], "hold": 2.4},
            {"move": "Nxb8", "head": "BLACK MUST\nTAKE IT", "sub": "And now the d-file is wide open.",
             "arrows": [("d1", "d8")], "hold": 2.0},
            {"move": "Rd8#", "head": "CHECKMATE", "sub": "The rook is guarded by the bishop on g5.",
             "arrows": [("g5", "d8")], "hold": 2.8},
            {"head": "THE OPERA\nGAME", "sound": "chime",
             "sub": "Paris, 1858: Morphy beat the Duke of Brunswick and Count Isouard from an opera box.",
             "hold": 4.0},
            {"head": "DID YOU\nSEE IT?", "sub": "Follow for a new chess challenge every day.", "hold": 2.2},
        ],
    },
    {
        "id": "champions_steinitz",
        "tag": "WORLD CHAMPIONS #1",
        "setup": HASTINGS,
        "steps": [
            {"head": "THE FIRST WORLD\nCHESS CHAMPION", "accent": True,
             "sub": "Wilhelm Steinitz, born in Prague in 1836.", "hold": 3.0},
            {"head": "1886: HE TAKES\nTHE TITLE", "sound": "chime",
             "sub": "10 wins, 5 losses and 5 draws against Johannes Zukertort.", "hold": 3.6},
            {"head": "HIS MOST FAMOUS\nATTACK",
             "sub": "Hastings, 1895. Aged 59, he faces Curt von Bardeleben.", "hold": 3.4},
            {"head": "WHITE TO MOVE\nWHAT WOULD YOU PLAY?", "sub": "Black's king is still stuck in the middle of the board.",
             "countdown": True, "hold": 5},
            {"move": "Rxe7+", "head": "ROOK TAKES\nBISHOP!", "sub": "Rxe7+ and the rook cannot safely be captured.",
             "hold": 2.4},
            {"move": "Kf8", "hold": 0.4},
            {"move": "Rf7+", "head": "CHECK", "sub": "The rook keeps chasing the king.", "hold": 1.0},
            {"move": "Kg8", "hold": 0.4},
            {"move": "Rg7+", "head": "CHECK AGAIN", "hold": 1.2},
            {"move": "Kh8", "hold": 0.4},
            {"move": "Rxh7+", "head": "AND AGAIN!", "sub": "A forced mate is coming.", "hold": 2.2},
            {"head": "HIS OPPONENT\nWALKED OUT", "sound": "chime",
             "sub": "Bardeleben left the hall without resigning. Steinitz then showed the winning line.",
             "hold": 4.2},
            {"head": "CHAMPION\nUNTIL 1894",
             "sub": "Then Emanuel Lasker took the crown. Follow for champion #2.", "hold": 3.2},
        ],
    },
    {
        "id": "history_queen",
        "tag": "CHESS HISTORY",
        "fen": "8/8/8/8/3Q4/8/8/8",
        "steps": [
            {"head": "THE QUEEN USED\nTO BE WEAK", "accent": True,
             "sub": "For centuries her normal move was just one square.",
             "dots": ["c3", "e3", "c5", "e5"], "hold": 3.2},
            {"move": "d4e5", "head": "ONE SQUARE.\nDIAGONALLY.", "sub": "That was her everyday move.",
             "dots": ["d4", "f4", "d6", "f6"], "hold": 1.6},
            {"move": "e5d4", "dots": ["c3", "e3", "c5", "e5"], "hold": 1.2},
            {"head": "SHE WASN'T EVEN\nA QUEEN", "sub": "The piece began as the ferz, the king's adviser.",
             "dots": ["c3", "e3", "c5", "e5"], "hold": 3.6},
            {"head": "AROUND 1475\nEVERYTHING CHANGED", "sound": "chime",
             "sub": "In Valencia, Spain, she gained the powers she has today.",
             "arrows": [("d4", "d8"), ("d4", "h8"), ("d4", "h4"), ("d4", "g1"),
                        ("d4", "d1"), ("d4", "a1"), ("d4", "a4"), ("d4", "a7")], "hold": 4.0},
            {"move": "d4d8", "head": "ANY DIRECTION", "sub": "As far as the way is clear.", "hold": 0.7},
            {"move": "d8h4", "hold": 0.7},
            {"move": "h4a4", "hold": 0.7},
            {"move": "a4d4", "hold": 0.7},
            {"head": "THEY CALLED IT\n'MAD QUEEN' CHESS", "sound": "chime",
             "sub": "The new game was far faster and far more deadly.", "hold": 3.6},
            {"head": "IT'S THE CHESS\nYOU PLAY TODAY",
             "sub": "The Valencian poem Scachs d'amor records it. Follow for more chess history.",
             "hold": 4.0},
        ],
    },
]
