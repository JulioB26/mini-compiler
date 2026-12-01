    n := 2
L1:
    ifFalse n < 20 goto L2
    prime := true
    d := 2
L3:
    t1 := d * d
    ifFalse t1 <= n goto L4
    ifFalse prime goto L4
    t2 := n / d
    t3 := t2 * d
    t4 := n - t3
    ifFalse t4 == 0 goto L5
    prime := false
L5:
    t5 := d + 1
    d := t5
    goto L3
L4:
    ifFalse prime goto L6
    print n
L6:
    t6 := n + 1
    n := t6
    goto L1
L2:
