# core/batch_runner.py
"""
Async Parallel Batch Execution Engine for Elearning Content Factory.
Executes independent lesson states concurrently within a session using a ThreadPoolExecutor.
Maintains 100% thread safety for database persistence and disk writes, with per-lesson error isolation.

STRICT CONTRACT: Zero mutation to Agent internal logic.
"""

import time
import os
import traceback
import concurrent.futures
from typing import List, Dict, Any, Callable, Tuple

from core.artifact_status import ArtifactStatus
from core.exceptions import PrerequisiteBlockedError

class BatchLessonExecutor:
    """
    Executes a list of lesson states concurrently using a managed ThreadPoolExecutor.
    """
    
    @staticmethod
    def _run_isolated(workflow_fn: Callable, state: Dict[str, Any], index: int) -> Tuple[Dict[str, Any], Any]:
        """
        Chạy một lesson; lesson hỏng chỉ hỏng riêng nó. Mọi đường chạy (một tác vụ, một luồng, nhiều luồng) dùng chung hàm
        này để cho cùng dạng kết quả. KeyboardInterrupt và SystemExit không bị bắt: người dùng vẫn dừng được cả lượt.
        """
        lesson_id = state.get("lesson_id", f"Lesson_{index+1}")
        try:
            res_state = workflow_fn(state)
            print(f"  [Batch Executor] [SUCCESS] Successfully finished: {lesson_id}")
            return res_state, None
        except PrerequisiteBlockedError as exc:
            print(f"  [Batch Executor] [BLOCKED] {lesson_id}: {exc.reason}")
            state.setdefault("artifacts_status", {})["session"] = ArtifactStatus.BLOCKED
            state["batch_error"], state["batch_blocked"] = exc.reason, True
            return state, exc
        except Exception as exc:
            traceback.print_exc()
            print(f"  [Batch Executor] [FAILED] Error processing {lesson_id}: {exc}")
            # Trả lại state nguyên vẹn sẽ khiến lesson hỏng hiện ra là "Pending" như
            # chưa chạy. Ghi rõ FAILED và nguyên nhân để báo cáo cuối không bỏ sót.
            state.setdefault("artifacts_status", {})["session"] = "FAILED"
            state.setdefault("review_logs", []).append(
                {"source": "Batch_Executor", "feedback": f"{type(exc).__name__}: {exc}"}
            )
            state["batch_error"] = str(exc)
            return state, exc

    @staticmethod
    def execute_batch(
        lesson_states: List[Dict[str, Any]],
        workflow_fn: Callable[[Dict[str, Any]], Dict[str, Any]],
        max_workers: int = 4
    ) -> List[Dict[str, Any]]:
        """
        Executes workflow_fn(state) in parallel for all lesson_states.
        Returns the list of completed final_states in original order.
        """
        total_tasks = len(lesson_states)
        if total_tasks == 0:
            return []
            
        if total_tasks == 1 or max_workers <= 1:
            print(f"  [Batch Executor] Sequential execution for {total_tasks} task(s)...")
            return [BatchLessonExecutor._run_isolated(workflow_fn, state, index)[0] for index, state in enumerate(lesson_states)]
            
        effective_workers = min(max_workers, total_tasks)
        print(f"\n=====================================================================")
        print(f"  [PARALLEL BATCH EXECUTOR] Launching {total_tasks} lessons across {effective_workers} worker threads...")
        print(f"=====================================================================")
        
        start_time = time.time()
        completed_results: Dict[int, Dict[str, Any]] = {}
        
        def _worker_wrapper(index: int, state: Dict[str, Any]) -> Tuple[int, Dict[str, Any], Exception]:
            print(f"  [Worker Thread] Started processing: {state.get('lesson_id', f'Lesson_{index+1}')}...")
            res_state, exc = BatchLessonExecutor._run_isolated(workflow_fn, state, index)
            return index, res_state, exc

        with concurrent.futures.ThreadPoolExecutor(max_workers=effective_workers) as executor:
            future_to_idx = {
                executor.submit(_worker_wrapper, idx, state): idx
                for idx, state in enumerate(lesson_states)
            }
            
            for future in concurrent.futures.as_completed(future_to_idx):
                idx, res_state, err = future.result()
                completed_results[idx] = res_state

        elapsed = time.time() - start_time
        print(f"  [PARALLEL BATCH EXECUTOR] Batch execution completed in {elapsed:.2f}s ({total_tasks} tasks).")
        
        # Return results ordered strictly by original index
        return [completed_results[i] for i in range(total_tasks)]


def execute_lessons_batch_parallel(
    lesson_states: List[Dict[str, Any]],
    workflow_fn: Callable[[Dict[str, Any]], Dict[str, Any]],
    max_workers: int = 4
) -> List[Dict[str, Any]]:
    """
    Public entrypoint for executing lesson states concurrently.
    """
    return BatchLessonExecutor.execute_batch(lesson_states, workflow_fn, max_workers)
