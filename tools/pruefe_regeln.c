/* Prueft die Spielregeln und den Computergegner von Wuehlgaenge auf dem PC:
 * Schieben hin und zurueck, Wege, neue Vorraete; dann spielen die Staerken
 * gegeneinander.
 *     gcc -O2 -w tools/pruefe_regeln.c -o pruefe && ./pruefe
 * SPDX-License-Identifier: Apache-2.0, 2026 (c) Johannes Moeller, Syhra */
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <stdint.h>
#include <assert.h>
typedef uint8_t byte; typedef int8_t sbyte; typedef uint16_t word; typedef int16_t sword;
typedef uint32_t dword; typedef int32_t sdword; typedef int Boolean;
#define TRUE 1
#define FALSE 0
#include "../Wuehl/wgregel.goh"

static void Plant(Board *b, byte *pos)
{
    int n = 0;
    for (int i = 0; i <= NUM_CELLS; i++) n += b->it[i] != 0;
    for (; n < 5; n++) { byte c = FreeCell(b, pos); assert(c != NO_CELL && !b->it[c]); b->it[c] = Rnd(9) ? 1 + Rnd(7) : IT_GOLD; }
}

/* ein Spiel mit n Spielern; Rueckgabe: Sieger */
static int Play(const int *lv, int n, int goal, int *rounds)
{
    Job j; Plan p; byte prev[56], order[56], path[56];
    static const byte home[4] = { 0, 7, 48, 55 };
    memset(&j, 0, sizeof j); MakeBoard(&j.bd);
    for (int i = 0; i < 4; i++) j.pos[i] = i < n ? home[i] : NO_CELL;
    j.goal = goal; j.ban = NO_LINE; Plant(&j.bd, j.pos);
    for (int t = 0; t < 1000; t++) {
        j.turn = t % n; j.level = lv[j.turn]; j.id = sWantId = 1;
        assert(Think(&j, &p)); assert(p.line < NUM_LINES && p.line != j.ban);
        j.bd.m[SPARE] = Turned(j.bd.m[SPARE], p.turns); Push(&j.bd, j.pos, p.line); j.ban = Opposite(p.line);
        Reach(&j.bd, j.pos[j.turn], prev, order); assert(prev[p.to] != NO_CELL);
        int k = PathTo(prev, j.pos[j.turn], p.to, path);
        j.score[j.turn] += WORTH(j.bd.it[j.pos[j.turn]]); j.bd.it[j.pos[j.turn]] = 0;
        for (int i = 0; i < k; i++) { j.score[j.turn] += WORTH(j.bd.it[path[i]]); j.bd.it[path[i]] = 0; }
        j.pos[j.turn] = p.to; Plant(&j.bd, j.pos);
        if (j.score[j.turn] >= goal) { *rounds += t / n + 1; return j.turn; }
    }
    return -1;
}

int main(void)
{
    sSeed = 4711;
    for (int r = 0; r < 20000; r++) {           /* hin und zurueck = wie vorher */
        Board a, b; byte pa[4], pb[4], pr[56], o[56]; MakeBoard(&a); b = a;
        for (int i = 0; i < 4; i++) pa[i] = pb[i] = Rnd(56);
        byte ln = Rnd(NUM_LINES), s, n; sbyte st; assert(Opposite(Opposite(ln)) == ln);
        LineOf(ln, &s, &st, &n);
        Push(&b, pb, ln); for (int i = 0; i < 4; i++) assert(pb[i] < 56);
        Push(&b, pb, Opposite(ln)); assert(!memcmp(&a, &b, sizeof a)); assert(!memcmp(pa, pb, 4));
        int c = Reach(&a, pa[0], pr, o); for (int i = 0; i < c; i++) { byte q[56]; assert(PathTo(pr, pa[0], o[i], q) <= i); }
    }
    puts("Schieben und Wege: in Ordnung");
    int pairs[][2] = { {1,0}, {2,1}, {3,2} };
    for (int k = 0; k < 3; k++) {
        int w = 0, rounds = 0, N = k == 2 ? 600 : 400;
        for (int g = 0; g < N; g++) { int lv[2] = { pairs[k][g & 1], pairs[k][!(g & 1)] }; int x = Play(lv, 2, 12, &rounds); w += (x == (g & 1)); }
        printf("Staerke %d gegen %d: %d von %d gewonnen, %.1f Runden\n", pairs[k][0], pairs[k][1], w, N, (double) rounds / N);
    }
    int rounds = 0, lv[4] = {1,1,1,1}; for (int g = 0; g < 200; g++) assert(Play(lv, 4, 12, &rounds) >= 0);
    printf("Vier Spieler, Ziel 12: %.1f Runden\n", rounds / 200.0);
    return 0;
}
