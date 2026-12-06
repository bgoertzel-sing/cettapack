#!/usr/bin/env python3
"""Write the S3 reference graphs (graphs/*.metta).

Every graph is PLN MeTTa as PeTTaChainer master reads it, plus directive comments:
  ;@query <goal>        the statement queried as (: $p <goal> $tv)
  ;@refine true         set_rule_refinement(True) before adding the statements
  ;@shared <text>       which owner is shared and how often (documentation only)
  !(set-base-rate &kb <pattern> <STV>)   a population prior (run before adding statements)
Names are synthetic (P, R, U, A, B, Report...). k is master's default evidence-confidence-k (800).
"""
import os

CARRIER = {
    'P': '(: carrierP (Implication (P $x) (AuxP $x)) (CTV (STV 0.5 1) (STV 0.5 1)))',
    'R': '(: carrierR (Implication (R $x) (AuxR $x)) (CTV (STV 0.5 1) (STV 0.5 1)))',
    'U': '(: carrierU (Implication (U $x) (AuxU $x)) (CTV (STV 0.5 1) (STV 0.5 1)))',
}


def report(goal, pos, neg, i=1):
    return [f'(: obsRule{i} (Implication {goal} (Report{i} now)) (CTV (STV {pos} 1) (STV {neg} 1)))',
            f'(: report{i} (Report{i} now) (STV 1 1))']


def base(pattern, s, c):
    return f'!(set-base-rate &kb {pattern} (STV {s} {c}))'


def And(*xs):
    return '(And ' + ' '.join(xs) + ')'


def Or(*xs):
    return '(Or ' + ' '.join(xs) + ')'


def P(x):
    return f'(P {x})'


TRAIN_RULE = ['(: ut1 (U train1) (STV 1 1))', '(: pt1 (P train1) (STV 1 1))',
              '(: ut0 (U train0) (STV 1 1))', '(: pt0 (P train0) (STV 0 1))']


def refined_rule(s1='0.5', c1='0.005', s0='0.5', c0='0.005'):
    return f'(: sharedRule (Implication (U $x) (P $x)) (CTV (STV {s1} {c1}) (STV {s0} {c0})))'


G = {}

# --- one population owner used 2, 3, 5 times -------------------------------------------
g = And(P('a'), P('b'))
G['g01_pop2_and'] = dict(query=g, shared='population (P $x) used 2x',
                         lines=[base('(P $x)', '0.6', '0.005'), CARRIER['P']] + report(g, '0.8', '0.1'))
g = Or(P('a'), P('b'), P('c'))
G['g02_pop3_or'] = dict(query=g, shared='population (P $x) used 3x',
                        lines=[base('(P $x)', '0.3', '0.01'), CARRIER['P']] + report(g, '0.7', '0.2'))
g = And(*[P(x) for x in 'abcde'])
G['g03_pop5_and'] = dict(query=g, shared='population (P $x) used 5x',
                         lines=[base('(P $x)', '0.7', '0.0025'), CARRIER['P']] + report(g, '0.9', '0.3'))
g = And(P('a'), P('b'), P('c'))
G['g04_pop3_member'] = dict(query=P('a'), shared='population (P $x) used 3x; a member is queried',
                            lines=[base('(P $x)', '0.5', '0.005'), CARRIER['P']] + report(g, '0.8', '0.1'))
# --- two population owners ---------------------------------------------------------------
g1, g2 = And(P('a'), P('b')), Or('(R c)', '(R d)')
G['g05_two_pops'] = dict(query=And(P('a'), '(R c)'), shared='populations (P $x) 2x and (R $x) 2x',
                         lines=[base('(P $x)', '0.6', '0.005'), base('(R $x)', '0.4', '0.01'),
                                CARRIER['P'], CARRIER['R']] + report(g1, '0.8', '0.1', 1) + report(g2, '0.3', '0.9', 2))
# --- population owner learned from a tally of training members ---------------------------
g = Or(P('a'), P('b'), P('c'))
G['g06_pop_tally3'] = dict(query=g, shared='population (P $x) from 3 positive, 1 negative training member, used 3x',
                           lines=[CARRIER['P'], '(: t1 (P t1) (STV 1 1))', '(: t2 (P t2) (STV 1 1))',
                                  '(: t3 (P t3) (STV 1 1))', '(: t0 (P t0) (STV 0 1))'] + report(g, '0.6', '0.2'))
# --- refined rule branch owner -----------------------------------------------------------
m = [P(f'a{i}') for i in range(3)]
G['g07_rule3_and'] = dict(query=And(*m), refine=True, shared='refined rule branch 1 used 3x',
                          lines=[refined_rule()] + TRAIN_RULE + [f'(: u{i} (U a{i}) (STV 1 1))' for i in range(3)]
                          + report(And(*m), '0.8', '0.1'))
m = [P(f'a{i}') for i in range(5)]
G['g08_rule5_or'] = dict(query=Or(*m), refine=True, shared='refined rule branch 1 used 5x',
                         lines=[refined_rule()] + TRAIN_RULE + [f'(: u{i} (U a{i}) (STV 1 1))' for i in range(5)]
                         + report(Or(*m), '0.7', '0.3'))
m = [P('a0'), P('a1')]
G['g09_rule2_soft_ante'] = dict(query=And(*m), refine=True,
                                shared='refined rule, both branches used 2x (uncertain antecedents)',
                                lines=[refined_rule('0.5', '0.005', '0.2', '0.005')] + TRAIN_RULE
                                + ['(: ut2 (U train2) (STV 0 1))', '(: pt2 (P train2) (STV 1 1))',
                                   '(: u0 (U a0) (STV 0.7 0.005))', '(: u1 (U a1) (STV 0.4 0.01))']
                                + report(And(*m), '0.9', '0.2'))
m = [P(f'a{i}') for i in range(3)]
G['g10_rule_and_pop'] = dict(query=Or(*m), refine=True,
                             shared='population (U $x) 3x and refined rule branches 3x',
                             lines=[base('(U $x)', '0.5', '0.005'), refined_rule()] + TRAIN_RULE
                             + report(Or(*m), '0.8', '0.2'))
G['g21_rule_and_pop_warm'] = dict(G['g10_rule_and_pop'], prequery=['(RuleTruth (Implication (U $x) (P $x)))'],
                                  shared='as g10, after one query of the rule\'s RuleTruth goal (its instances folded)')
# --- c=1 points ----------------------------------------------------------------------------
g = And(P('a'), P('b'), '(Q c)')
G['g11_point_pop'] = dict(query=g, shared='population (P $x) at c=1 (a point) used 2x, with an uncertain root',
                          lines=[base('(P $x)', '0.3', '1'), CARRIER['P'], '(: qc (Q c) (STV 0.6 0.01))']
                          + report(g, '0.8', '0.1'))
# --- c=0 uniform -----------------------------------------------------------------------------
g = Or('(A x)', '(B y)')
G['g12_uniform_roots'] = dict(query='(A x)', shared='none (two uniform roots; one has a c=0 fact)',
                              lines=['(: ax (A x) (STV 0.9 0))'] + report(g, '0.7', '0.2'))
# --- Not -----------------------------------------------------------------------------------
g = And(P('a'), '(Not (P b))')
G['g13_not_pop'] = dict(query=P('a'), shared='population (P $x) used 2x, once negated',
                        lines=[base('(P $x)', '0.5', '0.005'), CARRIER['P']] + report(g, '0.9', '0.1'))
g = Or('(Not (P a))', P('b'), P('c'))
G['g14_not_or_pop'] = dict(query=And(P('a'), P('b')), shared='population (P $x) used 3x inside Or with a Not',
                           lines=[base('(P $x)', '0.4', '0.01'), CARRIER['P']] + report(g, '0.2', '0.7'))
# --- soft facts on rule conclusions --------------------------------------------------------
G['g15_soft_obs_pop'] = dict(query='(A x1)', shared='population (A $x), but only x1 is discovered (x2, x3 are not connected to the query)',
                             lines=[base('(A $x)', '0.4', '0.005'),
                                    '(: linkAB (Implication (A $x) (B $x)) (CTV (STV 0.8 0.01) (STV 0.2 0.01)))',
                                    '(: b1 (B x1) (STV 0.9 0.5))', '(: b2 (B x2) (STV 0.2 0.3))',
                                    '(: b3 (B x3) (STV 0.7 0.9))'])
m = ['(A x1)', '(A x2)', '(A x3)']
G['g20_soft_obs_pop3'] = dict(query=Or(*m), shared='population (A $x) used 3x; soft reports on each B',
                              lines=[base('(A $x)', '0.4', '0.005'),
                                     '(: linkAB (Implication (A $x) (B $x)) (CTV (STV 0.8 0.01) (STV 0.2 0.01)))',
                                     '(: b1 (B x1) (STV 0.9 0.5))', '(: b2 (B x2) (STV 0.2 0.3))',
                                     '(: b3 (B x3) (STV 0.7 0.9))'])
# --- And/Or compounds over one owner -------------------------------------------------------
G['g16_and_or_pop'] = dict(query=P('c'), shared='population (P $x) used 3x by an And report and an Or report',
                           lines=[base('(P $x)', '0.5', '0.01'), CARRIER['P']]
                           + report(And(P('a'), P('b')), '0.8', '0.2', 1) + report(Or(P('b'), P('c')), '0.3', '0.9', 2))
g = Or(P('a'), P('b'))
G['g17_certain_or_pop'] = dict(query=And(P('a'), P('b')), shared='population (P $x) used 2x; Or observed with certainty',
                               lines=[base('(P $x)', '0.35', '0.005'), CARRIER['P']] + report(g, '1', '0'))
# --- no shared owner -----------------------------------------------------------------------
G['g18_chain_local'] = dict(query='(A s)', shared='none (one root, one stated link, soft report)',
                            lines=['(: as (A s) (STV 0.3 0.02))',
                                   '(: link (Implication (A s) (B s)) (CTV (STV 0.9 0.05) (STV 0.2 0.05)))',
                                   '(: bs (B s) (STV 0.8 0.6))'])
g = Or('(A s)', '(B s)')
G['g19_two_roots_local'] = dict(query='(A s)', shared='none (two roots with their own counts)',
                                lines=['(: as (A s) (STV 0.4 0.01))', '(: bs (B s) (STV 0.7 0.02))']
                                + report(g, '0.9', '0.05'))


def main():
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'graphs')
    os.makedirs(out, exist_ok=True)
    for name, spec in G.items():
        text = [f';@query {spec["query"]}', f';@shared {spec["shared"]}']
        if spec.get('refine'):
            text.append(';@refine true')
        for p in spec.get('prequery', []):
            text.append(f';@prequery {p}')
        text += spec['lines']
        with open(os.path.join(out, name + '.metta'), 'w') as fh:
            fh.write('\n'.join(text) + '\n')
    print(len(G), 'graphs written to', out)


if __name__ == '__main__':
    main()
