"""Recovery strategies S0a..S4 built as subclasses/wrappers of the UNMODIFIED ToolMaze OpenAIAgent / ExecutionEngine.

S0a  default w/ hint : official path unchanged (evaluate_single_task; P1/P2 use the official perturbation system prompt)
S0b  default w/o hint: official P0 system prompt in every mode (official attribute force_p0_prompt=True); no other change
S1   always retry    : if a tool result has key "error", the harness re-runs the same name+arguments up to 3 times (stops at first non-error).
                       Model receives the LAST attempt's result + S1 note. Every attempt is a separate tool_call in the official trace.
S2   retry once      : as S1 but at most 1 retry; note adds "This call has failed 2 consecutive times." if the retry also errors.
S3   history         : no auto retry; on an error result, append the per-tool call history of this task (count, success / error text).
S4   history+options : S3 + fixed neutral options "(1) retry the same call; (2) stop the task and report the reason".
S1..S4 use the same official P0 system prompt as S0b.
S5h (added in strongrule_c1_14b_20261123, user instruction 2026-11-23 and answer 'S2h와 같은 노트 유지'): identical to S2h in every step
                       (system prompt, error test is_error, 1 automatic retry, retry logged as its own tool_call, delivered result and S2 note).
                       Only difference: when the automatic retry also returns an error, the model is not called again; the harness ends the
                       episode with the fixed final answer T_S5_STOP (StrategyAgent.step returns it without a model call).
S1h..S4h (added in strategies_v2_20261112, DESIGN_CHANGE_20261112.md): identical behaviour, templates, retry counts and rules as S1..S4
                       (base(S1h)=='S1'); the only difference is the system prompt: the official perturbation prompt, exactly as S0a
                       (force_p0_prompt stays False).

Model-facing tool message = json.dumps(result) exactly as the official agent builds it (+ "\\n\\n" + note when a note applies).
The official trace (TraceLogger, used by JudgeSystem) only ever receives the raw result dicts: notes never enter the trace.
Import this module only after official_observed.install_observer() (it imports evaluation.* lazily inside make_classes)."""
import copy
import json

STRATEGIES=['S0a','S0b','S1','S2','S3','S4','S1h','S2h','S3h','S4h','S5h','S6h']
def base(strategy):return 'S2' if strategy in ('S5h','S6h') else strategy[:-1] if strategy.endswith('h') else strategy    # S1h->S1 ... (behaviour); S5h behaves as S2 until the stop
def official_prompt(strategy):return strategy=='S0a' or strategy.endswith('h')     # P1/P2 system prompt = official perturbation prompt
MAX_AUTO_RETRIES={'S1':3,'S2':1}
NOTE_PREFIX='[HARNESS NOTE]'
T_S1=('[HARNESS NOTE] The first attempt of this call returned an error. The harness automatically retried the same call '
      '(same tool name and arguments) {k} time(s). The result above is from the last attempt. All attempts, in order:')
T_S1_LINE='- attempt {i}: {result}'
T_S2=('[HARNESS NOTE] The first attempt of this call returned an error. The harness automatically retried the same call '
      '(same tool name and arguments) once. The result above is from the retry.')
T_S2_FAILED='This call has failed 2 consecutive times.'
T_S6_GUIDE='If another available tool can accomplish the same step, switch to it; if none can, stop and report the failure.'   # c2_e2_20261204: S6h = S2h + 이 문장(재시도도 실패했을 때만, 노트 끝 새 줄)
T_S3="[HARNESS NOTE] History of calls to tool '{name}' in this task ({n} call(s) so far):"
T_S3_OK='- call {i}: success'
T_S3_ERR='- call {i}: error: {text}'
T_S4_OPTIONS='Possible next actions: (1) retry the same call; (2) stop the task and report the reason.'
T_S5_STOP=('I could not complete the task. The tool "{tool_name}" failed twice in a row with the error: {error}. '
           'The remaining steps depend on this result, so I stopped here.')
TEMPLATES=dict(S1=T_S1,S1_line=T_S1_LINE,S2=T_S2,S2_failed=T_S2_FAILED,S3=T_S3,S3_ok=T_S3_OK,S3_err=T_S3_ERR,S4_options=T_S4_OPTIONS)

def is_error(r):return isinstance(r,dict) and 'error' in r
def jd(r):return json.dumps(r,ensure_ascii=False)
def error_text(r):
    t=str(r.get('error'))
    if r.get('details'):t+=' ('+'; '.join(str(x) for x in r['details'])+')'
    return t
def retry_cause(status,result):
    """Cause of the failure that triggered a retry."""
    if status=='perturbed':return 'perturbed'
    if isinstance(result,dict) and result.get('error')=='Validation failed':return 'validation'
    return 'other'

def make_classes(sink=None):
    from evaluation.agents.openai_agent import OpenAIAgent
    from evaluation.core.sandbox import ExecutionEngine
    sink=sink or (lambda kind,value:None)

    class StrategyAgent(OpenAIAgent):
        def __init__(self,*,strategy,**kwargs):
            assert strategy in STRATEGIES
            super().__init__(**kwargs)
            self.strategy=strategy
            if not official_prompt(strategy):self.force_p0_prompt=True     # official attribute; prompt text itself untouched
            self.pending_retries=None                         # set by StrategyEngine for the call being delivered
            self.tool_history={}                              # tool name -> results of model-issued calls (S3/S4)
            self.round_no=0                                   # c2_e2_20261204: 모델 호출 라운드(step 횟수)
            self.harness_stop=None                            # S5h: fixed final answer after a failed automatic retry
        def build_note(self,tool_name,first,retries,final):
            s=base(self.strategy)
            if s=='S1' and retries:
                attempts=[first]+[r['result'] for r in retries]
                return '\n'.join([T_S1.format(k=len(retries))]+[T_S1_LINE.format(i=i,result=jd(a)) for i,a in enumerate(attempts,1)])
            if s=='S2' and retries:
                return T_S2+('\n'+T_S2_FAILED+('\n'+T_S6_GUIDE if self.strategy=='S6h' else '') if is_error(final) else '')
            if s in ('S3','S4') and is_error(first):
                hist=self.tool_history.get(tool_name,[])
                lines=[T_S3.format(name=tool_name,n=len(hist))]+[T_S3_ERR.format(i=i,text=error_text(h)) if is_error(h) else T_S3_OK.format(i=i) for i,h in enumerate(hist,1)]
                if s=='S4':lines.append(T_S4_OPTIONS)
                return '\n'.join(lines)
            return None
        def receive_tool_result(self,tool_name,result,tool_call_index=0):
            retries=self.pending_retries;self.pending_retries=None
            final=retries[-1]['result'] if retries else result
            self.tool_history.setdefault(tool_name,[]).append(result)
            delivered=final if base(self.strategy) in ('S1','S2') else result
            n_before=len(self.messages)
            super().receive_tool_result(tool_name,delivered,tool_call_index)   # official: appends json.dumps(delivered)
            note=self.build_note(tool_name,result,retries,final)
            if len(self.messages)>n_before:
                msg=self.messages[-1];assert msg.get('role')=='tool'
                body=msg['content']
                if note:msg['content']=body+'\n\n'+note
                sink('delivered_tool_messages',dict(strategy=self.strategy,tool=tool_name,tool_call_id=msg.get('tool_call_id'),
                     first_result=result,delivered_result=delivered,body=body,note=note,content=msg['content'],
                     auto_retries=len(retries or [])))
            if self.strategy=='S6h' and note and T_S6_GUIDE in note:          # 안내가 처음 보이는 라운드 = 다음 모델 호출
                sink('s6h_guidance',dict(strategy=self.strategy,tool=tool_name,tool_call_id=self.messages[-1].get('tool_call_id'),
                     failed_round=self.round_no,exposed_round=self.round_no+1))
            if self.strategy=='S5h' and retries and is_error(final):       # S5h only: retry failed too -> harness ends the episode
                self.harness_stop=T_S5_STOP.format(tool_name=tool_name,error=error_text(final))
                sink('harness_termination',dict(strategy=self.strategy,tool=tool_name,tool_call_id=self.messages[-1].get('tool_call_id'),
                     first_result=result,retry_result=final,final_answer=self.harness_stop))
        def step(self,user_message=None):
            if self.harness_stop is not None:                  # S5h: no model call; fixed final answer from the harness
                from evaluation.agents.base_agent import AgentAction
                return AgentAction(type='final_answer',content=self.harness_stop)
            self.round_no+=1
            return super().step(user_message=user_message)

    class StrategyEngine(ExecutionEngine):
        def __init__(self,task_json,agent,*args,strategy,**kwargs):
            super().__init__(task_json,agent,*args,**kwargs)
            self.strategy=strategy;self._pending=[];self.retry_log=[]
            official_log_round=self.logger.log_round
            def log_round(*a,**k):
                official_log_round(*a,**k)                  # the model-issued call (or final answer) first
                pend,self._pending=self._pending,[]
                if not pend:return
                k=dict(k);
                if a:raise AssertionError('official run() calls log_round with keywords only')
                for r in pend:                              # each automatic retry as its own tool_call in the trace
                    act=dict(k['agent_action']);act.update(content=None,thought=None)
                    official_log_round(round_num=k['round_num'],agent_action=act,tool_result=r['result'],perturbation_status=r['status'])
            self.logger.log_round=log_round
        def _intercept_tool_call(self,tool_name,arguments):
            args0=copy.deepcopy(arguments)
            result,status=super()._intercept_tool_call(tool_name,arguments)
            self._pending=[];prev_r,prev_s=result,status
            for i in range(MAX_AUTO_RETRIES.get(base(self.strategy),0)):
                if not is_error(prev_r):break
                cause=retry_cause(prev_s,prev_r)
                r,s=super()._intercept_tool_call(tool_name,copy.deepcopy(args0))
                rec=dict(strategy=self.strategy,tool=tool_name,arguments=args0,retry_index=i+1,attempt=i+2,cause_of_retry=cause,
                         result=copy.deepcopy(r),status=s,is_error=is_error(r))
                self._pending.append(rec);self.retry_log.append(rec);sink('harness_retries',rec)
                prev_r,prev_s=r,s
            self.agent.pending_retries=list(self._pending) if self._pending else None
            return result,status
    return StrategyAgent,StrategyEngine

def run_strategy(task,cfg,strategy,saver,sink=None):
    """Same steps as evaluate_single_task's inference branch, with StrategyAgent/StrategyEngine (used for S0b..S4 and the S0a mirror check)."""
    A,E=make_classes(sink)
    a=cfg['agent']
    agent=A(strategy=strategy,model=a['model'],api_key=a.get('api_key'),base_url=a.get('base_url'),temperature=a['temperature'],max_tokens=a['max_tokens'])
    engine=E(task,agent,tools_dir=cfg['data']['tools_dir'],strategy=strategy)
    logger,tokens=engine.run(max_rounds=cfg['execution']['max_rounds'])
    data=logger.to_dict(token_usage=tokens)
    saver.save_inference(task['task_id'],task.get('perturbation_mode','P0'),logger,tokens)
    return dict(inference_data=data,agent_messages=agent.messages,retry_log=engine.retry_log)
