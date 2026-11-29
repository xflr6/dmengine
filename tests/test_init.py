import pathlib

import pytest

import dmengine

EXAMPLES_DIR = pathlib.Path(__file__).parent.parent / 'examples'


@pytest.mark.parametrize('filename', list(EXAMPLES_DIR.glob('*.yaml')),
                         ids=lambda x: x.name)
def test_calculate(tmp_path, filename):
    assert filename.suffix == '.yaml'
    assert filename.exists() and filename.stat().st_size

    analysis = dmengine.calculate(filename, directory=tmp_path, report=True)
    assert isinstance(analysis, dmengine.Analysis)
    assert analysis.filename == filename

    results = pathlib.Path(analysis.results)
    assert results.suffix == '.yaml' and results != filename
    assert results.exists() and results.stat().st_size

    report = analysis.report
    assert isinstance(report, dmengine.Report)
    assert pathlib.Path(report.analysis) == results

    report_path = pathlib.Path(analysis.report.filename)
    assert report_path.suffix == '.tex'
    assert report_path.exists() and report_path.stat().st_size

    pdf_path = pathlib.Path(analysis.report.pdfname)
    assert pdf_path.suffix == '.pdf'
    assert not pdf_path.exists()
