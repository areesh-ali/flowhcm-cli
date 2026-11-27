"""Dynamic shell completion generator (bash, zsh, fish) from argparse definitions."""

from __future__ import annotations

import argparse
from typing import Dict, List, Tuple


def _extract_tree(parser: argparse.ArgumentParser) -> Tuple[List[str], Dict[str, List[str]], Dict[str, Dict[str, List[str]]]]:
    """Extract global options, top-level commands -> subcommands, and per-subcommand flags."""
    global_opts: List[str] = []
    sub_map: Dict[str, List[str]] = {}
    opt_map: Dict[str, Dict[str, List[str]]] = {}

    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            for cmd_name, sub_p in action.choices.items():
                sub_cmds: List[str] = []
                cmd_opts: List[str] = []
                sub_opt_map: Dict[str, List[str]] = {}
                for s_act in sub_p._actions:
                    if isinstance(s_act, argparse._SubParsersAction):
                        for sc_name, sc_p in s_act.choices.items():
                            sub_cmds.append(sc_name)
                            sc_opts: List[str] = []
                            for opt_act in sc_p._actions:
                                sc_opts.extend(opt_act.option_strings)
                            sub_opt_map[sc_name] = sorted(set(sc_opts))
                    else:
                        cmd_opts.extend(s_act.option_strings)
                sub_map[cmd_name] = sorted(sub_cmds)
                opt_map[cmd_name] = {"__root__": sorted(set(cmd_opts)), **sub_opt_map}
        else:
            global_opts.extend(action.option_strings)

    return sorted(set(global_opts)), sub_map, opt_map


def generate_completion(parser: argparse.ArgumentParser, shell: str) -> str:
    """Generate a shell completion script for bash, zsh, or fish."""
    shell_l = shell.strip().lower()
    global_opts, sub_map, opt_map = _extract_tree(parser)
    top_cmds = sorted(sub_map.keys())

    if shell_l == "bash":
        cases = []
        for cmd, subs in sub_map.items():
            if subs:
                cases.append(
                    f'        {cmd})\n'
                    f'            COMPREPLY=($(compgen -W "{" ".join(subs)}" -- "$cur"))\n'
                    f'            return 0\n'
                    f'            ;;'
                )
        return (
            "# bash completion for flowhcm\n"
            "_flowhcm_completions() {\n"
            '    local cur prev\n'
            '    cur="${COMP_WORDS[COMP_CWORD]}"\n'
            '    prev="${COMP_WORDS[COMP_CWORD-1]}"\n'
            '    if [[ $COMP_CWORD -eq 1 ]]; then\n'
            f'        COMPREPLY=($(compgen -W "{" ".join(top_cmds + global_opts)}" -- "$cur"))\n'
            '        return 0\n'
            '    fi\n'
            '    case "${COMP_WORDS[1]}" in\n'
            + "\n".join(cases) + "\n"
            '    esac\n'
            f'    COMPREPLY=($(compgen -W "{" ".join(global_opts)}" -- "$cur"))\n'
            '}\n'
            'complete -F _flowhcm_completions flowhcm flowhcm.py\n'
        )

    if shell_l == "zsh":
        lines = [
            "#compdef flowhcm flowhcm.py",
            "_flowhcm() {",
            "  local -a commands",
            "  commands=(",
        ]
        for cmd in top_cmds:
            lines.append(f"    '{cmd}:{cmd} commands'")
        lines.append("  )")
        lines.append("  if (( CURRENT == 2 )); then")
        lines.append("    _describe 'command' commands")
        lines.append("    return")
        lines.append("  fi")
        lines.append("  case $words[2] in")
        for cmd, subs in sub_map.items():
            if subs:
                sub_desc = " ".join(f"'{s}'" for s in subs)
                lines.append(f"    {cmd}) _values 'subcommand' {sub_desc} ;;")
        lines.append("  esac")
        lines.append("}")
        lines.append("compdef _flowhcm flowhcm flowhcm.py")
        return "\n".join(lines) + "\n"

    if shell_l == "fish":
        lines = ["# fish completion for flowhcm"]
        top_list = " ".join(top_cmds)
        for cmd in top_cmds:
            lines.append(f"complete -c flowhcm -n 'not __fish_seen_subcommand_from {top_list}' -a '{cmd}'")
            for sub in sub_map[cmd]:
                lines.append(f"complete -c flowhcm -n '__fish_seen_subcommand_from {cmd}' -a '{sub}'")
        return "\n".join(lines) + "\n"

    raise ValueError(f"Unsupported shell '{shell}'. Expected bash, zsh, or fish.")
