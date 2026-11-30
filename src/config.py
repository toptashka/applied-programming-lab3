from enum import Enum

# Размеры игрового стакана (в клетках)
BOARD_ROWS: int = 20
BOARD_COLS: int = 10

# Псевдоним типа для читаемости аннотаций: неизменяемая матрица из 0 и 1
ShapeMatrix = tuple[tuple[int, ...], ...]


# Перечисление всех семи классических фигур Тетриса
class TetrominoType(Enum):
    LINE = "line"          # палка (I)
    SQUARE = "square"      # квадрат (O)
    T_SHAPE = "t_shape"    # буква T
    S_SHAPE = "s_shape"    # зигзаг S
    Z_SHAPE = "z_shape"    # зигзаг Z
    J_SHAPE = "j_shape"    # уголок J
    L_SHAPE = "l_shape"    # уголок L


# Стартовые матрицы фигур (используем квадратные матрицы, чтобы поворот работал чисто)
TETROMINO_SHAPES: dict[TetrominoType, ShapeMatrix] = {
    TetrominoType.LINE: (
        (0, 0, 0, 0),
        (1, 1, 1, 1),
        (0, 0, 0, 0),
        (0, 0, 0, 0),
    ),
    TetrominoType.SQUARE: (
        (1, 1),
        (1, 1),
    ),
    TetrominoType.T_SHAPE: (
        (1, 1, 1),
        (0, 1, 0),
        (0, 0, 0),
    ),
    TetrominoType.S_SHAPE: (
        (0, 1, 1),
        (1, 1, 0),
        (0, 0, 0),
    ),
    TetrominoType.Z_SHAPE: (
        (1, 1, 0),
        (0, 1, 1),
        (0, 0, 0),
    ),
    TetrominoType.J_SHAPE: (
        (0, 1, 0),
        (0, 1, 0),
        (1, 1, 0),
    ),
    TetrominoType.L_SHAPE: (
        (0, 1, 0),
        (0, 1, 0),
        (0, 1, 1),
    )
}