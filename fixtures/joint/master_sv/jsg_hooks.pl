% Read-only instrumentation for PeTTaChainer master (no master file is changed).
% wrap_predicate/4 logs, for each admitted event graph, the goal, the product
% moments m(E[N],E[Z],E[N^2],E[NZ],E[Z^2]) that event_node_answer/2 receives,
% its a(S,V,Kind), each component's moments, and the TV node_stv/4 returns.
:- module(jsg_hooks, [jsg_install/0, jsg_dump/1]).
:- dynamic jsg_rec/1.

jsg_install :-
    nb_setval(jsg_in, none),
    wrap_predicate(user:graph_moments(Ms, Fs, G, Vs, TV), jsg, W1,
        setup_call_cleanup(nb_setval(jsg_in, g(G)),
                           ( W1, jsg_log(graph(G, TV)) ),
                           nb_setval(jsg_in, none))),
    wrap_predicate(event_node:event_node_answer(M, A), jsg, W2,
        ( W2, ( nb_current(jsg_in, g(G)) -> jsg_log(answer(G, M, A)) ; true ) )),
    wrap_predicate(event_node:event_node_expectations(P, T, Gs, Pay, Mo), jsg, W3,
        ( W3, ( nb_current(jsg_in, g(G)) -> length(T, NT), jsg_log(component(G, NT, P, Mo)) ; true ) )),
    ( Ms = Ms, Fs = Fs, Vs = Vs, Gs = Gs, Pay = Pay -> true ; true ).

jsg_log(T) :- format(string(S), '~q', [T]), assertz(jsg_rec(S)).
jsg_dump(L) :- findall(S, jsg_rec(S), L).
