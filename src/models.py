from src import exceptions
from src.config import ShapeMatrix, TETROMINO_SHAPES, TetrominoType, BOARD_ROWS, BOARD_COLS


class Tetromino:
    def __init__(self, piece_type: TetrominoType, row: int = 0, col: int = 0) -> None:
        self._piece_type: TetrominoType = self._validate_piece_type(piece_type)
        self._matrix: ShapeMatrix = TETROMINO_SHAPES[piece_type]
        self._row: int = self._validate_int(row)
        self._col: int = self._validate_int(col)

    @property
    def piece_type(self) -> TetrominoType:
        return self._piece_type

    @property
    def matrix(self) -> ShapeMatrix:
        return self._matrix

    @property
    def row(self) -> int:
        return self._row

    @property
    def col(self) -> int:
        return self._col
    
    def move(self, d_row: int, d_col: int) -> None:
        self._row += self._validate_int(d_row)
        self._col += self._validate_int(d_col)

    def get_rotated_matrix(self, clockwise: bool = True) -> ShapeMatrix:
        if clockwise:
            return tuple(zip(*self._matrix[::-1]))
        return tuple(zip(*self._matrix))[::-1]

    def rotate(self, clockwise: bool = True) -> None:
        self._matrix = self.get_rotated_matrix(clockwise)

    def get_cells(self, row: int | None = None, col: int | None = None, matrix: ShapeMatrix | None = None) -> list[tuple[int, int]]:
        target_row = self._row if row is None else self._validate_int(row)
        target_col = self._col if col is None else self._validate_int(col)
        target_matrix = self._matrix if matrix is None else matrix

        cells: list[tuple[int, int]] = []
        for r_idx, matrix_row in enumerate(target_matrix):
            for c_idx, cell in enumerate(matrix_row):
                if cell == 1:
                    cells.append((target_row + r_idx, target_col + c_idx))
        return cells

    def _validate_piece_type(self, piece_type: TetrominoType) -> TetrominoType:
        if not isinstance(piece_type, TetrominoType):
            raise exceptions.InvalidConfigError("Such a figure does not exist")
        if piece_type not in TETROMINO_SHAPES:
            raise exceptions.InvalidConfigError(f"No matrix is defined in the config for the {piece_type.value} piece type")
        return piece_type

    def _validate_int(self, value: int) -> int:
        if not (isinstance(value, int) and not isinstance(value, bool)):
            raise exceptions.InvalidConfigError("Value must be an integer")
        return value


class Board:
    def __init__(self, width: int = BOARD_COLS, height: int = BOARD_ROWS) -> None:
        self._width: int = self._validate_positive_int(width)
        self._height: int = self._validate_positive_int(height)
        self._grid: list[list[TetrominoType | None]] = [[None] * self._width for _ in range(self._height)]
        self._last_cleared_rows: tuple[int, ...] = ()

    @property
    def width(self) -> int:
        return self._width

    @property
    def height(self) -> int:
        return self._height

    @property
    def grid(self) -> tuple[tuple[TetrominoType | None, ...], ...]:
        return tuple(tuple(row) for row in self._grid)

    @property
    def last_cleared_rows(self) -> tuple[int, ...]:
        return self._last_cleared_rows

    def can_place(self, cells: list[tuple[int, int]]) -> bool:
        for r, c in cells:
            if not (0 <= r < self._height and 0 <= c < self._width):
                return False
            if self._grid[r][c] is not None:
                return False
        return True

    def lock_piece(self, piece: Tetromino) -> None:
        cells = piece.get_cells()
        if not self.can_place(cells):
            raise exceptions.InvalidStateTransitionError("The cell is either occupied or does not fit into the board")
        for r, c in cells:
            self._grid[r][c] = piece.piece_type

    def clear_full_lines(self) -> int:
        self._last_cleared_rows = tuple(
            idx for idx, row in enumerate(self._grid) if None not in row
        )
        remaining_rows = [row for row in self._grid if None in row]
        cleared_count = self._height - len(remaining_rows)

        if cleared_count > 0:
            empty_rows: list[list[TetrominoType | None]] = [
                [None] * self._width for _ in range(cleared_count)
            ]
            self._grid = empty_rows + remaining_rows

        return cleared_count

    @classmethod
    def from_grid(cls, grid: list[list[TetrominoType | None]]) -> "Board":
        if not isinstance(grid, list) or not grid:
            raise exceptions.InvalidConfigError("Grid must be a non-empty list")
        height = len(grid)
        if not isinstance(grid[0], list) or not grid[0]:
            raise exceptions.InvalidConfigError("Grid rows must be non-empty lists")
        width = len(grid[0])

        board = cls(width=width, height=height)
        validated_grid: list[list[TetrominoType | None]] = []
        for row in grid:
            if not isinstance(row, list) or len(row) != width:
                raise exceptions.InvalidConfigError("All grid rows must have the same width")
            validated_row: list[TetrominoType | None] = []
            for cell in row:
                if cell is not None and not isinstance(cell, TetrominoType):
                    raise exceptions.InvalidConfigError("Grid cell must be TetrominoType or None")
                validated_row.append(cell)
            validated_grid.append(validated_row)

        board._grid = validated_grid
        return board

    def _validate_positive_int(self, value: int) -> int:
        if not (isinstance(value, int) and not isinstance(value, bool)):
            raise exceptions.InvalidConfigError("Value must be an integer")
        if value <= 0:
            raise exceptions.InvalidConfigError("The board size must be positive")
        return value
