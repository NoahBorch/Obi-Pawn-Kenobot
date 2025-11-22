
#search.py
import time
import chess

from engine.evaluation.evaluation import evaluate_position, MVV_LVA, add_check_bonus, CHECKMATE_BASE_SCORE, set_last_logged_phase
from ui.terminal_prints import print_board_clean
from utils.counters import update_total_counters
from utils.log import logger
from utils.debug_config import debug_config, get_debug_config
from utils.config import get_global_depth, set_global_depth, get_iterative_deepening, get_iterative_depth, set_iterative_depth, get_qDepth, set_qDepth_restricted, set_qDepth_removed
from utils.game_phase import calculate_game_phase, get_last_logged_phase


GLOBAL_DEPTH = get_global_depth()
qDepth = get_qDepth()
try:
    global_depth = get_global_depth()
except ValueError:
    logger.error("Global depth not set. Using default value of 3.")
    global_depth = 3

debug_search = get_debug_config("search")
debug_move_ordering = get_debug_config("move_ordering")
debug_play = get_debug_config("play")



def order_moves(board, quiescence=False):
    all_moves = list(board.legal_moves)
    check_bonus = 100
    # Sort moves by their type
    checkmates = []
    promotions = []
    captures = []
    checks = []
    non_captures = []
    for move in all_moves:
        # board.push(move)
        # if board.is_checkmate():
        #     checkmates.append(move)
        # board.pop()
        if move.promotion:
            promotions.append(move)
        elif board.gives_check(move):
            board.push(move)
            if board.is_checkmate():
                checkmates.append(move)
                board.pop()
                return checkmates
            else: checks.append(move)
            board.pop()
        elif board.is_capture(move):
            captures.append(move)
        else:
            non_captures.append(move)
        
    if debug_move_ordering and checkmates: 
        logger.debug(f"Found {len(checkmates)} checkmate move(s): {checkmates}")

    if debug_move_ordering:
        logger.debug(f"Ordering moves: {len(promotions)} promotions, {len(captures)} captures, {len(checks)} checks, {len(non_captures)} non-captures")
        logger.debug(f"Promotions: {len(promotions)}, Captures: {len(captures)}, Checks: {len(checks)}, Non-captures: {len(non_captures)}")
        logger.debug(f"All captures: {captures}")

    #Sort captures by MVV - LVA
    captures.sort(key=lambda x: MVV_LVA(board, x) + add_check_bonus(board,x,check_bonus), reverse=True)
    
    if quiescence:
        return checkmates + promotions + captures + checks 
    return checkmates + promotions + captures + checks + non_captures

        
def is_quiet(board):
    #NO LONGER USED
    for move in board.legal_moves:
        if board.is_capture(move) or board.gives_check(move) or move.promotion:
            return False
    return True


def quiescence_search(board, depth, alpha, beta):
    
    """
    Perform a quiescence search on the given board.

    A quiescence search is a search of the most relevant moves, which are moves that are captures, checks, or promotions.
    This search is used to extend the search tree beyond the horizon of the main search, by searching all possible captures until there are no more captures left.
    This helps to reduce the horizon effect, which is the problem of not seeing the consequences of a move far enough into the future.

    :param board: The board to search
    :param alpha: The alpha value for alpha-beta pruning
    :param beta: The beta value for alpha-beta pruning
    :return: The best evaluation score of all possible moves
    """
    max_eval = evaluate_position(board, use_board_outcome=False)

    if depth == 0 or board.outcome():
        return max_eval
    if max_eval >= beta:
        return beta
    if max_eval > alpha:
        alpha = max_eval

    for move in order_moves(board, quiescence=True):
        board.push(move)
        eval = -quiescence_search(board, depth - 1 , -beta, -alpha)
        board.pop()
        if eval > max_eval:
            max_eval = eval
        alpha = max(alpha, eval)
        if alpha >= beta:
            break 
    return max_eval
        




VALID = True
INVALID = False
def negamax_alpha_beta(board, depth, max_depth, alpha= -float('inf'), beta = float('inf'), start_time = None, time_budget = None):
    """
    New Negamax alpha beta search function, using the python chess board object. This function is the old negamax function, 
    but changed to work with my new chess bot. It uses the python chess board object and the evaluate_position function.
    :param board: The chess board, currently uses the python chess board object
    :param depth: The depth to search
    :param alpha: The alpha value for alpha beta pruning
    :param beta: The beta value for alpha beta pruning
    :return: The evaluation score of the best move
    """

    if start_time and time_budget:
        elapsed_time = time.perf_counter() - start_time
        if elapsed_time >= time_budget:
            return 0, INVALID
    
    if board.outcome():
        eval = evaluate_position(board) 
        if eval == CHECKMATE_BASE_SCORE:
            return CHECKMATE_BASE_SCORE - depth, VALID
        elif eval == -CHECKMATE_BASE_SCORE:
            return -CHECKMATE_BASE_SCORE + depth, VALID
        return 0, VALID
    
    elif (board.can_claim_threefold_repetition() or board.can_claim_fifty_moves()):
        return 0, VALID
    
    elif depth >= max_depth:
        return quiescence_search(board, 6, alpha, beta), VALID
    
    ordered_moves = order_moves(board)
    max_eval = -float('inf')
    for move in ordered_moves:
        board.push(move)
        eval, valid = negamax_alpha_beta(board, depth + 1, max_depth, -beta, -alpha, start_time, time_budget)
        if valid == INVALID:
            return 0, INVALID
        eval = -eval
        board.pop()
        
        if eval >= CHECKMATE_BASE_SCORE:
            return eval, VALID
        
        if eval > max_eval:
            max_eval = eval
        alpha = max(alpha, eval)
        if alpha >= beta:
            break 

    return max_eval, VALID
  

def find_best_move(board, start_time=None, time_budget=None):
    """
    Find the best move in the given board.

    This function performs a negamax search of the given board to find the best move. The search is performed up to a given depth, and can be limited by a time budget. If a time budget is provided, the search will be stopped once the time limit is exceeded.

    Parameters:
        board (chess.Board): The chess board to search.
        depth (int): The maximum depth of the search. Must be a positive integer.
        time_budget (float, optional): The maximum time in seconds to spend on the search. If None, the search will not be limited by time.

    Returns:
        tuple: A tuple containing the best move (as a chess.Move object) and the evaluation of that move (as an integer).
    """

    if not start_time:
        start_time = time.perf_counter()
    
    scored_moves = [(move, 0) for move in board.legal_moves]
    if len(scored_moves) == 0:
        return None, 0

    max_depth = 0
    while True:
        max_eval = -float('inf')
        best_move_idx = -1
        alpha = -float('inf')
        beta = float('inf')

        for move_idx in range(len(scored_moves)):
            current_move = scored_moves[move_idx][0]
            
            board.push(current_move)
            eval, valid = negamax_alpha_beta(board, 0, max_depth, -beta, -alpha, start_time, time_budget)
            if valid == INVALID:
                if best_move_idx == -1:
                    return scored_moves[0]
                return scored_moves[best_move_idx]
            eval = -eval
            board.pop()
        
            if eval > max_eval:
                max_eval = eval
                best_move_idx = move_idx

            alpha = max(alpha, eval)
            scored_moves[move_idx] = (current_move, eval)
        
        scored_moves.sort(key=lambda x: x[1], reverse=True)
        max_depth += 1


