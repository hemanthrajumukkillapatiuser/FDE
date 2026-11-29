# match is same as switch statment
# available after 3.10 version

day = 6

match day:
    case 1: print("Day is monday")
    case 2: print("Day is monday") 
    case _: print("Day can be anything")

# Combine values 

match day:
    case 1 | 3 | 5 | 7: print("odd day")
    case 2 | 4 | 6: print("even day")

# guarding conditions 
willCelebrate = True 

match day:
    case 1 | 3 | 5 | 7 if willCelebrate: print("odd day")
    case 2 | 4 | 6 if willCelebrate: print("even day")
