
import chess

from utils.log import logger
from utils.debug_config import get_debug_config
#from engine.evaluation.evaluation import count_opponents_material_no_pawns this would be a circular import so I define it here instead
from utils.constants import PHASE_OPENING, PHASE_MIDGAME, PHASE_ENDGAME, PIECE_VALUES 


debug_game_phase = get_debug_config("game_phase")
piece_value = PIECE_VALUES




def count_opponents_material_no_pawns(board):
    """
    Count the opponent's material on the board excluding pawns.
    :param board: The chess board, currently uses the python chess board object
    :return: A tuple containing the material count for the opponent without pawns.
    """
    opponents_material_score = 0
    for square, piece in board.piece_map().items():
        if piece.piece_type == chess.PAWN:
            continue
        elif piece.color != board.turn:
            opponents_material_score += piece_value[piece.piece_type]
    return opponents_material_score

def calculate_game_phase(board: chess.Board) -> str:
    """
    Calculate the game phase based on the current board state.
    
    Parameters:
        board: chess.Board - current board state.

    Returns:
        str: One of 'opening', 'midgame', or 'endgame'
    """

    opponent_material_without_pawns = count_opponents_material_no_pawns(board)


    if opponent_material_without_pawns <= 1300:
        phase = PHASE_ENDGAME
    elif board.fullmove_number <= 10:
        phase = PHASE_OPENING
    else:
        phase = PHASE_MIDGAME

    return phase


