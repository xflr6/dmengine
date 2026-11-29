from .common import tabular
from .features import render_features
from .inputs import render_slotlist
from .tools import grouper
from .vis import render_exponent


def is_transitive(paradigm) -> bool:
    filled_headers = tuple(map(bool, paradigm['headers']))
    return {(True, False): False, (True, True): True}[filled_headers]


def intrans_paradigm(headers, cells, *,
                     center: bool = False) -> str:
    rows = list(zip(headers[0], cells))
    return tabular(rows, col_headings=False, cnt_table=center)


def trans_paradigm(headers, cells, *,
                   caption: str = '', center: bool = False) -> str:
    (hrows, hcols) = headers
    ncols = len(hcols)
    table_rows = [[caption] + hcols]
    table_rows.extend([head] + list(rows)
                      for head, rows in zip(hrows, grouper(ncols, cells)))
    return tabular(table_rows, cnt_table=center)


def collumns(cells, n_cols, n_rows):
    n_cells = n_cols * n_rows
    for i in range(n_cols):
        yield cells[i:n_cells:n_rows]


def folded_paradigm(headers, cells, *,
                    center: bool = False) -> str:
    (r_headers, c_headers) = headers
    (n_rows, n_cols) = map(len, headers)

    def itertabs():
        for h, col in zip(c_headers, collumns(cells, n_rows, n_cols)):
            rows = [['', h]] + list(zip(r_headers, col))
            yield tabular(rows, cnt_table=center)

    return '\n'.join(itertabs())


def para_logs(paradigms, worklog):
    log_cursor = 0
    for paradigm in paradigms:
        log_slice = slice(log_cursor, log_cursor + len(paradigm['inputs']))
        yield paradigm, worklog[log_slice]
        log_cursor = log_slice.stop


def paradigms(paradigms, worklog):

    def iterparts():
        for paradigm, logs in para_logs(paradigms, worklog):
            yield '\\subsection{%s}\n' % paradigm['name']
            para_func = trans_paradigm if is_transitive(paradigm) else intrans_paradigm
            spellouts = [l['spellout'] for l in logs]  # noqa: E741
            cells = list(map(render_exponent, spellouts))
            yield para_func(paradigm['headers'], cells)

    return ''.join(iterparts())


def trans_inp(inp) -> str:
    return ''.join(render_features(f, brackets=True) for f in inp)


def input_paradigms(paradigms) -> str:

    def iterparts():
        yield '\\small\n'
        for paradigm in paradigms:
            yield '\\subsection{%s}\n' % paradigm['name']
            para_func = folded_paradigm if is_transitive(paradigm) else intrans_paradigm
            cells = list(map(trans_inp, paradigm['inputs']))
            yield para_func(paradigm['headers'], cells, center=True)

    return ''.join(iterparts())


def input_paradigms_processed(paradigms, worklog) -> str:

    def iterparts():
        yield '\\small\n'
        for paradigm, logs in para_logs(paradigms, worklog):
            yield '\\subsection{%s}\n' % paradigm['name']
            para_func = folded_paradigm if is_transitive(paradigm) else intrans_paradigm
            cells = [render_slotlist(log['input_pst']) for log in logs]
            yield para_func(paradigm['headers'], cells, center=True)

    return ''.join(iterparts())
