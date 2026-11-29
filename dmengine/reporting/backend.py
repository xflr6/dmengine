"""Compile LaTeX file to PDF, optionally open in viewer."""

import contextlib
import operator
import os
import platform
import subprocess

from . import tools

__all__ = ['compile']

PLATFORM = platform.system().lower()


def no_compile(filename, *, view: bool = False) -> None:
    raise NotImplementedError('platform not supported')


def pdflatex_compile(filename, *, view: bool = False) -> None:
    """Compile LaTeX file by running pdflatex three times."""
    cmd = ['pdflatex', '-output-format=pdf', '-interaction=batchmode', '-halt-on-error']
    if (compile_dir := os.path.dirname(filename)):
        cmd.append(f'-output-directory={compile_dir}')
    cmd.append(filename)

    for _ in range(3):
        subprocess.run(cmd, check=True)
    if view:
        open_viewer(tools.swapext(filename, 'pdf'))


def latexmk_compile(filename, *, view: bool = False) -> None:
    """Compile LaTeX file with the latexmk perl script."""
    cmd = ['latexmk', '-pdf', '-silent']
    if view:
        cmd.append('-pv')
    (compile_dir, filename) = os.path.split(filename)
    cmd.append(filename)

    with contextlib.chdir(compile_dir):
        subprocess.run(cmd, check=True)


def texify_compile(filename, *, view: bool = False) -> None:
    """Compile LaTeX file using MikTeX's texify utility."""
    cmd = ['texify', '--pdf', '--batch', '--verbose', '--quiet']
    if view:
        cmd.append('--run-viewer')
    (compile_dir, filename) = os.path.split(filename)  # texify has issues with remote directory
    cmd.append(filename)

    with contextlib.chdir(compile_dir):
        subprocess.run(cmd, check=True)


@operator.call
def compile(platform=PLATFORM):
    compile_funcs = {'darwin': pdflatex_compile,
                     'linux': pdflatex_compile,
                     'windows': texify_compile}
    return compile_funcs.get(platform, no_compile)


def no_view(filepath) -> None:
    raise NotImplementedError('platform not supported')


def view_darwin(filepath) -> None:
    """Open filepath with its default application (mac)."""
    subprocess.Popen(['open', filepath])


def view_linux(filepath) -> None:
    """Open filepath in the user's preferred application (linux)."""
    subprocess.Popen(['xdg-open', filepath])


def view_windows(filepath) -> None:
    """Start filepath with its associated application (windows)."""
    os.startfile(os.path.normpath(filepath))


@operator.call
def open_viewer(platform=PLATFORM):
    view_funcs = {'darwin': view_darwin,
                  'linux': view_linux,
                  'windows': view_windows}
    return view_funcs.get(platform, no_view)
