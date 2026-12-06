% jsg-integrate e2e: SWI janus bridge from a CeTTa (PeTTa-lang) program to the joint tier (jsg_tier.py).
% A MeTTa expression is a Prolog list; py_call raises instantiation_error on unbound variables
% (the rule templates carry $t), so each variable is named '$_vN' (fresh per call) first.
:- use_module(library(janus)).
:- prolog_load_context(directory, D), py_add_lib_dir(D).

jsg_nv(T, C) :- copy_term(T, C), term_variables(C, Vs), jsg_bindv(Vs, 0).
jsg_bindv([], _).
jsg_bindv([V|Vs], N) :- atom_concat('$_v', N, V), N1 is N + 1, jsg_bindv(Vs, N1).

jsg_rules(L, N)      :- jsg_nv(L, C), py_call(jsg_tier:rules(C), N).
jsg_tell(L, N)       :- jsg_nv(L, C), py_call(jsg_tier:tell(C), N).
jsg_observe(K, L, N) :- jsg_nv(L, C), py_call(jsg_tier:observe(K, C), N).
jsg_ask(K, Keys, R)  :- py_call(jsg_tier:ask(K, Keys), R0), jsg_atoms(R0, R).
jsg_atoms(S, A) :- string(S), !, atom_string(A, S).
jsg_atoms(L, A) :- is_list(L), !, maplist(jsg_atoms, L, A).
jsg_atoms(X, X).
jsg_stats(S)         :- py_call(jsg_tier:stats_line(), S).
