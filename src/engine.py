import random

from src import exceptions
from src.config import (
    BASE_FALL_INTERVAL_MS,
    FALL_INTERVAL_STEP_MS,
    HARD_DROP_POINTS_PER_CELL,
    LINE_CLEAR_POINTS,
    LINES_PER_LEVEL,
    MIN_FALL_INTERVAL_MS,
    TETROMINO_SHAPES,
    GameState,
    TetrominoType,
)
from src.models import Board, Tetromino


class GameEngine:
    def __init__(self, board: Board | None = None) -> None:
        if board is not None and not isinstance(board, Board):
            raise exceptions.InvalidConfigError("board must be a Board instance")

        self._board: Board = board if board is not None else Board()
        self._state: GameState = GameState.MENU
        self._current_piece: Tetromino | None = None
        self._next_piece: Tetromino | None = None
        self._score: int = 0
        self._lines_cleared: int = 0
        self._level: int = 1

    @property
    def board(self) -> Board:
        return self._board

    @property
    def state(self) -> GameState:
        return self._state

    @property
    def current_piece(self) -> Tetromino | None:
        return self._current_piece

    @property
    def next_piece(self) -> Tetromino | None:
        return self._next_piece

    @property
    def score(self) -> int:
        return self._score

    @property
    def lines_cleared(self) -> int:
        return self._lines_cleared

    @property
    def level(self) -> int:
        return self._level

    @property
    def fall_interval_ms(self) -> int:
        raw_interval = BASE_FALL_INTERVAL_MS - (self._level - 1) * FALL_INTERVAL_STEP_MS
        return max(MIN_FALL_INTERVAL_MS, raw_interval)

    def start(self) -> None:
        if self._state != GameState.MENU:
            raise exceptions.InvalidStateTransitionError(
                f"Cannot start game from state: {self._state.value}"
            )

        self._start_session()

    def pause(self) -> None:
        if self._state != GameState.PLAYING:
            raise exceptions.InvalidStateTransitionError(
                f"Cannot pause game from state: {self._state.value}"
            )

        self._state = GameState.PAUSED

    def resume(self) -> None:
        if self._state != GameState.PAUSED:
            raise exceptions.InvalidStateTransitionError(
                f"Cannot resume game from state: {self._state.value}"
            )

        self._state = GameState.PLAYING

    def restart(self) -> None:
        if self._state == GameState.MENU:
            raise exceptions.InvalidStateTransitionError(
                "Cannot restart game before it has started"
            )

        self._board = Board(width=self._board.width, height=self._board.height)
        self._start_session()

    def return_to_menu(self) -> None:
        if self._state == GameState.MENU:
            return

        self._board = Board(width=self._board.width, height=self._board.height)
        self._current_piece = None
        self._next_piece = None
        self._score = 0
        self._lines_cleared = 0
        self._level = 1
        self._state = GameState.MENU

    def load_session(
        self,
        board: Board,
        current_piece: Tetromino,
        next_piece: Tetromino,
        score: int,
        lines_cleared: int,
        level: int,
    ) -> None:
        if not isinstance(board, Board):
            raise exceptions.InvalidConfigError("board must be a Board instance")
        if not isinstance(current_piece, Tetromino) or not isinstance(next_piece, Tetromino):
            raise exceptions.InvalidConfigError("Pieces must be Tetromino instances")
        for val in (score, lines_cleared, level):
            if not (isinstance(val, int) and not isinstance(val, bool)):
                raise exceptions.InvalidConfigError("Session stats must be integers")
        if score < 0 or lines_cleared < 0 or level < 1:
            raise exceptions.InvalidConfigError("Invalid session stats values")
        if not board.can_place(current_piece.get_cells()):
            raise exceptions.InvalidConfigError("Saved current piece does not fit on the board")

        self._board = board
        self._current_piece = current_piece
        self._next_piece = next_piece
        self._score = score
        self._lines_cleared = lines_cleared
        self._level = level
        self._state = GameState.PAUSED

    def _start_session(self) -> None:
        self._score = 0
        self._lines_cleared = 0
        self._level = 1
        self._current_piece = self._create_random_piece()
        self._next_piece = self._create_random_piece()

        if self._board.can_place(self._current_piece.get_cells()):
            self._state = GameState.PLAYING
        else:
            self._state = GameState.GAME_OVER

    def move_left(self) -> bool:
        if self._state != GameState.PLAYING or self._current_piece is None:
            return False

        candidate_cells = self._current_piece.get_cells(col=self._current_piece.col - 1)

        if self._board.can_place(candidate_cells):
            self._current_piece.move(0, -1)
            return True

        return False

    def move_right(self) -> bool:
        if self._state != GameState.PLAYING or self._current_piece is None:
            return False

        candidate_cells = self._current_piece.get_cells(col=self._current_piece.col + 1)

        if self._board.can_place(candidate_cells):
            self._current_piece.move(0, 1)
            return True

        return False

    def rotate(self, clockwise: bool = True) -> bool:
        if self._state != GameState.PLAYING or self._current_piece is None:
            return False

        matrix_rotated = self._current_piece.get_rotated_matrix(clockwise)
        candidate_cells = self._current_piece.get_cells(matrix=matrix_rotated)

        if self._board.can_place(candidate_cells):
            self._current_piece.rotate(clockwise)
            return True

        return False

    def step_down(self) -> bool:
        if self._state != GameState.PLAYING or self._current_piece is None:
            return False

        candidate_cells = self._current_piece.get_cells(row=self._current_piece.row + 1)

        if self._board.can_place(candidate_cells):
            self._current_piece.move(1, 0)
            return True

        self._lock_current_piece()
        return False

    def hard_drop(self) -> int:
        if self._state != GameState.PLAYING or self._current_piece is None:
            return 0

        dropped_rows = 0
        while self.step_down():
            dropped_rows += 1

        self._score += dropped_rows * HARD_DROP_POINTS_PER_CELL
        return dropped_rows

    def _create_random_piece(self) -> Tetromino:
        piece_type = random.choice(list(TetrominoType))
        piece_width = len(TETROMINO_SHAPES[piece_type][0])
        start_col = (self._board.width - piece_width) // 2
        return Tetromino(piece_type, row=0, col=start_col)

    def _lock_current_piece(self) -> None:
        if self._current_piece is None:
            return

        self._board.lock_piece(self._current_piece)
        cleared_lines = self._board.clear_full_lines()
        self._update_score(cleared_lines)
        self._spawn_next_piece()

    def _update_score(self, cleared_lines: int) -> None:
        if cleared_lines <= 0:
            return

        self._score += LINE_CLEAR_POINTS.get(cleared_lines, 0) * self._level
        self._lines_cleared += cleared_lines
        self._level = self._lines_cleared // LINES_PER_LEVEL + 1

    def _spawn_next_piece(self) -> None:
        self._current_piece = (
            self._next_piece
            if self._next_piece is not None
            else self._create_random_piece()
        )
        self._next_piece = self._create_random_piece()

        if not self._board.can_place(self._current_piece.get_cells()):
            self._state = GameState.GAME_OVER