"""Read-only audit of real Stan output. No fitting or synthetic optimizer steps."""
import logging
from pathlib import Path
import re
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

def _vec(row, name, size):
    return np.asarray([row[next(c for c in (f'{name}[{i}]', f'{name}.{i}') if c in row.index)]
                       for i in range(1, size + 1)], dtype=float)

def _meta(fit):
    """Keep actual method and stop text, never infer convergence from k alone."""
    result = {'algorithm': None, 'termination': None, 'initial_alpha': None,
              'history_size': None, 'progress': []}
    try:
        files = fit.runset.csv_files
        with open(files[0], encoding='utf-8') as file:
            for line in file:
                if not line.startswith('#'):
                    break
                for key, dest in [('algorithm', 'algorithm'), ('init_alpha', 'initial_alpha'), ('history_size', 'history_size')]:
                    match = re.match(r'\s*#\s*'+key+r'\s*=\s*([^\s]+)', line)
                    if match:
                        result[dest] = match[1] if key == 'algorithm' else float(match[1])
    except (AttributeError, OSError, IndexError, ValueError):
        pass
    try:
        log = Path(fit.runset.stdout_files[0]).read_text(encoding='utf-8', errors='replace')
        for line in log.splitlines():
            if re.search(r'(Optimization terminated|Convergence detected|Maximum number of iterations|Line search failed|Error evaluating model)', line, re.I):
                result['termination'] = (result['termination'] or '') + line.strip() + '\n'
            # Stdout is kept separate from CSV records: row numbers are NOT
            # assumed to correspond to progress iterations or line searches.
            match = re.match(r'^\s*(\d+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+(\d+)(?:\s|$)', line)
            if match:
                q = [float(x) for x in match.groups()]
                if np.isfinite(q).all():
                    result['progress'].append(dict(iteration=int(q[0]), lp=q[1], dx=q[2], grad_norm=q[3], alpha=q[4], alpha0=q[5], evaluations=int(q[6])))
    except (AttributeError, OSError, IndexError):
        pass
    return result

def build_optimizer_trace(model):
    """Store parameters + one feature matrix; reconstruct all weeks in the UI.

    CSV rows use Stan's output precision. Initial state is analytical; final
    state uses Prophet's actual fitted params. Neither is called a CSV record.
    """
    try:
        if model.growth != 'linear' or model.seasonality_mode != 'additive' or model.mcmc_samples != 0:
            return {'status': 'unsupported', 'message': 'Chỉ hỗ trợ Prophet tuyến tính cộng, MAP.'}
        hist = model.history
        X, priors, masks, _ = model.make_all_seasonality_features(hist)
        xx = X.to_numpy(dtype=float)
        tt = hist['t'].to_numpy(dtype=float)
        yy = hist['y_scaled'].to_numpy(dtype=float)
        cps = np.asarray(model.changepoints_t, dtype=float)
        beta_priors = np.asarray(priors, dtype=float)
        holidays = masks['holidays'].to_numpy(dtype=bool) if 'holidays' in masks else np.zeros(xx.shape[1], dtype=bool)
        additive = masks['additive_terms'].to_numpy(dtype=bool)
        multiplicative = masks['multiplicative_terms'].to_numpy(dtype=bool)
        if multiplicative.any():
            return {'status': 'unsupported', 'message': 'Có thành phần nhân; không áp dụng công thức cộng.'}
        xx = xx * additive[None, :]
        fit = getattr(model, 'stan_fit', None)
        if fit is None:
            return {'status': 'unavailable', 'message': 'Không có kết quả Stan (ví dụ chuỗi hằng).'}
        initial_k, initial_m = model.linear_growth_init(hist)
        tau = float(model.changepoint_prior_scale)
        hinges = np.maximum(tt[:,None] - cps[None,:], 0)
        def state(kind, record, k, m, delta, beta, sigma, lp=None):
            k, m, sigma = float(k), float(m), float(sigma)
            delta, beta = np.asarray(delta, dtype=float).ravel(), np.asarray(beta, dtype=float).ravel()
            if len(delta) != len(cps) or len(beta) != xx.shape[1] or sigma <= 0 or not np.isfinite(np.r_[k,m,sigma,delta,beta]).all():
                raise ValueError('Tham số Stan không hợp lệ')
            err = yy - (k*tt+m+hinges@delta+xx@beta)
            sse = float(err@err); weighted = float(tt@err)
            parts = [len(yy)*float(np.log(sigma)), sse/(2*sigma*sigma), k*k/50, m*m/50,
                     float(np.abs(delta).sum())/tau, float(np.sum((beta/beta_priors)**2))/2, sigma*sigma/.5]
            grad = k/25-weighted/(sigma*sigma)
            if not np.isfinite([sse, weighted, grad, *parts]).all():
                raise ValueError('Hàm mục tiêu không hữu hạn')
            return dict(kind=kind, record=record,k=k,m=m,delta=delta.tolist(),beta=beta.tolist(),sigma=sigma,
                        lp=float(lp) if lp is not None and np.isfinite(lp) else None,sse=sse,weighted_error=weighted,
                        gradient_k=grad,objective=sum(parts),parts=parts)
        initial = state('initial', 0, initial_k, initial_m, np.zeros(len(cps)), np.zeros(xx.shape[1]), 1)
        final = state('final', None, np.mean(model.params['k']), np.mean(model.params['m']),
                      np.mean(model.params['delta'],axis=0),np.mean(model.params['beta'],axis=0),np.mean(model.params['sigma_obs']))
        records=[]; total=0; skipped=[]; message=None
        try:
            saved = getattr(fit, 'optimized_iterations_pd', None)
            if not isinstance(saved, pd.DataFrame) and getattr(fit, 'runset', None) is not None:
                # Compatibility with older CmdStanPy: actual CSV, only if
                # header says save_iterations = 1 (otherwise just final row).
                path=fit.runset.csv_files[0]
                with open(path, encoding='utf-8') as file:
                    header=''.join(line for line in file if line.startswith('#'))
                if re.search(r'#\s*save_iterations\s*=\s*1\b',header):
                    saved=pd.read_csv(path,comment='#')
            if isinstance(saved,pd.DataFrame):
                total=len(saved)
                for i, row in enumerate(saved.itertuples(index=False,name=None),1):
                    r=pd.Series(row,index=saved.columns)
                    try:
                        records.append(state('stan',i,r['k'],r['m'],_vec(r,'delta',len(cps)),_vec(r,'beta',xx.shape[1]),r['sigma_obs'],r.get('lp__')))
                    except (ValueError, KeyError, StopIteration, TypeError, ArithmeticError):
                        skipped.append(i)
            else:
                message='Stan không cung cấp bản ghi trung gian; chỉ có khởi tạo và kết quả cuối.'
        except Exception:
            logger.warning('Không đọc được toàn bộ CSV tối ưu',exc_info=True)
            message='Không đọc được nhật ký trung gian; không tạo vòng giả.'
        meta=_meta(fit)
        return dict(status='ok' if records else 'partial', message=message, total_records=total, skipped=skipped,
                    initial=initial, final=final, records=records, features=xx.tolist(), feature_names=list(map(str,X.columns)),
                    holiday_mask=holidays.tolist(), beta_priors=beta_priors.tolist(), changepoints=cps.tolist(),
                    tau=tau, meta=meta)
    except Exception:
        logger.warning('Không thể lập bảng kiểm toán tối ưu; vẫn giữ dự báo gốc.',exc_info=True)
        return {'status':'unavailable','message':'Không đọc được dữ liệu kiểm toán tối ưu; dự báo chính thức không bị thay đổi.'}
