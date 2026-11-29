"""automata_extensions : extensions de automata-lib par héritage/mixins.

Expose directement :class:`ExtendedDFA` et :class:`ExtendedNFA`, qui
combinent ``automata.fa.dfa.DFA``/``automata.fa.nfa.NFA`` avec tous les
mixins de :mod:`automata_extensions.mixins`.

Example:
    >>> from automata_extensions import ExtendedDFA
    >>> dfa = ExtendedDFA(
    ...     states={"q0", "q1"},
    ...     input_symbols={"0", "1"},
    ...     transitions={"q0": {"0": "q0", "1": "q1"}, "q1": {"0": "q0", "1": "q1"}},
    ...     initial_state="q0",
    ...     final_states={"q1"},
    ... )
    >>> dfa.reconnait("01")
    True
"""

from automata_extensions.classes import ExtendedDFA, ExtendedNFA

__all__ = ["ExtendedDFA", "ExtendedNFA"]
