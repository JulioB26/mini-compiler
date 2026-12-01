    n := 27
    steps := 0
    peak := n
L1:
    ifFalse n != 1 goto L2
    t1 := n / 2
    t2 := t1 * 2
    t3 := n - t2
    ifFalse t3 == 0 goto L3
    t4 := n / 2
    n := t4
    goto L4
L3:
    t5 := 3 * n
    t6 := t5 + 1
    n := t6
L4:
    ifFalse n > peak goto L5
    peak := n
L5:
    t7 := steps + 1
    steps := t7
    goto L1
L2:
    print steps
    print peak
    target := 1000
    root := 0
L6:
    t8 := root + 1
    t9 := root + 1
    t10 := t8 * t9
    ifFalse t10 <= target goto L7
    t11 := root + 1
    root := t11
    goto L6
L7:
    print root
    x := 1
    x.1 := 2
    x.2 := false
    print x.2
    t12 := x.1 + 10
    x.1 := t12
    print x.1
    print x
