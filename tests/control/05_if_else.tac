    x := 2
    y := 9
    z := 0
    ifFalse x < y goto L1
    z := 1
    goto L2
L1:
    z := 0
L2:
    print z
    ifFalse z == 0 goto L3
    print 100
L3:
    score := 75
    ifFalse score >= 90 goto L4
    print 4
    goto L5
L4:
    ifFalse score >= 80 goto L6
    print 3
    goto L7
L6:
    ifFalse score >= 70 goto L8
    print 2
    goto L9
L8:
    print 0
L9:
L7:
L5:
