from src import exceptions
from src.config import ShapeMatrix, TETROMINO_SHAPES, TetrominoType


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