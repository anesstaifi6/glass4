import arabic_reshaper
from bidi.algorithm import get_display
def arparser(x): 
    if x is None: 
        return "" 
    return get_display(arabic_reshaper.reshape(str(x)))
