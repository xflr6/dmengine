TRANSLATE = [('->', '$\\rightarrow$'),
             ('...', '\\dots '),
             ('[', '$[$'),
             (']', '$]$'),
             ('_', '\\_')]


def translate(string: str) -> str:
    for old, new in TRANSLATE:
        string = string.replace(old, new)
    return string


def tabular(table, *,
            row_headings: bool = True,
            col_headings: bool = True,
            cnt_content: bool = False,
            cnt_table: bool = False) -> str:
    n_cols = len(table[0])
    table = iter(table)

    def iterparts():
        if cnt_table:
            yield '\\begin{center}\n'
        yield '\\begin{tabular}[t]{l%s*{%d}{%s}}\n' % ('|' if row_headings else '',
                                                       n_cols - 1,
                                                       'c' if cnt_content else 'l')
        if col_headings:
            yield '\t%s\\\\\\hline\n' % '\t&'.join(next(table))
        for row in table:
            cols = iter(row)
            yield '\t%s\t&%s\\\\\n' % (next(cols), '\t&'.join(cols))
        yield '\\end{tabular}\n'
        if cnt_table:
            yield '\\end{center}\n'

    return ''.join(iterparts())
