from typing import Callable, Union, Optional
from readchar import readkey, key
from termcolor import colored
from queue import Queue
import sys
import os
import re


# first 31 ascii characters are control characters ignored by the autocomplete 
ASCIICTRL = 31

def autocomplete(autocompleteList: list[str] = [], updateAutocomplete: Callable[[str], Optional[list[str]]] = None, prompt: str = "", inputColor: Union[str, tuple[int, int, int]] = "light_grey", 
                 autocompleteColor: Union[str, tuple[int, int, int]] = "white", supressColorWarning: bool = False, exitOnEsc: bool = False):
    """Function for console input with autocomplete feature.
    
    Args:
        autocompleteList (list[str]): list of possible autocomplete candidates.

        updateAutocomplete (str -> list[str]): function for updating the autocomplete list based on current input string.
                                               Will be called on all accepted key strokes other than left-right arrow keys (which don't change the string).
                                               If the function returns a list of strings, that list of strings overwrites the autocomplete list.
                                               If it returns None, the autocomplete list remains unchanged.

        prompt (str): the prompt for the user input.

        inputColor (str | (int, int, int)): the color for the user-inputed text (the default is the standard console light gray).
                                            If string, must be compatible with termcolor.colored.
                                            If int tuple, it will be the RGB values.

        autocompleteColor(str | (int, int, int)): the color for the autocomplete text (default is white).
                                                  If string, must be compatible with termcolor.colored.
                                                  If int tuple, it will be the RGB values.

        supressColorWarning (bool): set this to True if the 'grey' color option prints visibly in the terminal, 
                                    in order to supress the warning for it.

        exitOnEsc (bool): allows exiting this function by pressing ESC (function returns None).
    
    Returns:
        The entered input, or None if Esc was pressed and exitOnEsc is True.
    
    """
    if not supressColorWarning and "grey" in [inputColor, autocompleteColor]:
        cls()
        moveCursor(0, 0)
        print("autocomplete warning: termcolor 'grey' may not be visible in the terminal.")
        print("Consider changing it to 'light_grey' - the standard color of text in terminal.")
        print("Otherwise, use 'supressColorWarning=True' to supress this warning.\n")
        print("Press enter to continue.\n")
        waitForEnter()

    # removing non-string autocomplete options and empty automcomplete options, just in case
    autocompleteList = [option for option in autocompleteList if type(option) is str and (option and not option.isspace())]

    print(prompt, end='', flush=True)
    
    lastAutocomplete    = ""
    currentAutocomplete = ""
    autocompletePos = -1 # using arrow keys up and down to cycle through all autocomplete option which include string
    stringPos = 0 # position for moving left and right through string 
    string = ""
    while True: 
        char = readkey()

        # 1 < len(char) for multiple-character keys like the arrow keys 
        if 1 < len(char):
            # moving left/right through string
            if char in [key.LEFT, key.RIGHT]:
                if char == key.LEFT:
                    if 1 <= stringPos:
                        print('\b', end='', flush=True)
                        stringPos -= 1
            
                if char == key.RIGHT:
                    if stringPos <= len(string) - 1:
                        print(string[stringPos], end='', flush=True)
                        stringPos += 1
            
                continue

            # cycling through the autocomplete list with up/down
            if char in [key.UP, key.DOWN]:
                if autocompletePos == -1: # new up/down cycle
                    upDownMatches = [option for option in autocompleteList if string in option]

                if char == key.UP:
                    autocompletePos += 1
                    if len(upDownMatches) - 1 < autocompletePos:
                        autocompletePos = 0
                if char == key.DOWN:
                    autocompletePos -= 1
                    if autocompletePos < 0:
                        autocompletePos = len(upDownMatches) - 1

                # at least two autocomplete matches to cycle between or string is not already equal to the singular match
                if 2 <= len(upDownMatches) or (upDownMatches and string != upDownMatches[0]):
                    # removing last autocomplete
                    replaceString = string[stringPos:] + ' ' * len(lastAutocomplete) + '\b' * len(lastAutocomplete)

                    # removing previous input for string and moving cursor to beginning position
                    replaceString += '\b' * len(string) + ' ' * len(string) + '\b' * len(string)

                    # adding current autocomplete
                    replaceString += upDownMatches[autocompletePos]

                    # printing it all in one go for smoother experience
                    print(replaceString, end='', flush=True)

                    # !! actually changing the string to the autocomplete option
                    string = upDownMatches[autocompletePos]

                    # cursor moves to the end of the new autocompleted string
                    stringPos = len(string)

            # ignoring all other multiple-character keys
            else:
                continue

        elif char != key.ESC: # ignoring ESC when exitOnEsc is False
            # reseting up/down cycle if arrow keys are not pressed
            # even if it is left/right being pressed, those are the only ones which don't change the actual string
            autocompletePos = -1


        # confirm input
        if char == key.ENTER:
            print()
            return string

        # exiting by pressing Esc
        if char == key.ESC: 
            # exit if active
            if exitOnEsc:
                return None
            # otherwise ignore the character
            else: 
                continue


        # first, changing the input string based on key
        # tab (for autocomplete)
        if char == key.TAB:
            stringPos = len(string) # stringPos will save the position from where the autocomplete was triggered
        
            if string != "":
                string += lastAutocomplete
            elif autocompleteList:
                string = autocompleteList[0]

        # backspace
        elif char == key.BACKSPACE:
            # only allow backspace when string is not empty and when not in the first position in string
            if 1 <= stringPos:
                string = string[:stringPos - 1] + string[stringPos:]

        # normal char to be printed
        # ctrl+j is '\n' and that fucks things up
        elif char not in [key.UP, key.DOWN, '\n'] and ASCIICTRL < ord(char):
            string = string[:stringPos] + char + string[stringPos:]


        # update autocompleteList
        if updateAutocomplete:
            newAutocomplete = updateAutocomplete(string)
            if newAutocomplete is not None:
                autocompleteList = newAutocomplete
                autocompletePos = -1 # if the autocomplete list is updated, the previous up/down position is not valid anymore
                
        # find next autocomplete option
        if string:
            # searches for first autocomplete option that starts with the inputted string
            # the string != complete is so that when the string is one of the existing options, it autocompletes to the next match
            currentAutocomplete = next((complete for complete in autocompleteList if complete.startswith(string) and string != complete), "")[len(string):]
            # input(string)
            # input(lastAutocomplete)

        # delete autocomplete when string becomes empty
        else:
            currentAutocomplete = ""


        # then, actually printing the changes to the string and to the autocomplete
        # tab
        if char == key.TAB:
            # adding the autocompleted part of the string
            replaceString = colored(string[stringPos:], inputColor)

            # adding the next autocomplete, if it exists (think hitting tab on 'test' with 'testing' being the next autocomplete option)
            if currentAutocomplete: 
                replaceString += colored(currentAutocomplete, autocompleteColor) + '\b' * len(currentAutocomplete)

            # printing it all in one go for smoother experience
            print(replaceString, end='', flush=True)

            stringPos = len(string)

        # backspace
        elif char == key.BACKSPACE:
            # only allow backspace when string is not empty and when not in the first position in string
            if 1 <= stringPos: 
                # treating backspace at the very end separately, since it functions differently
                if stringPos == len(string) + 1: 
                    replaceString = ""

                    # autocomplete option has been changed, therefore the previous autocomplete is cleared
                    if lastAutocomplete != currentAutocomplete[1:]:
                        replaceString += ' ' * len(lastAutocomplete) + '\b' * len(lastAutocomplete)

                    # the actual deletion of the character
                    replaceString += '\b \b'

                    # autocomplete option has been changed, therefore the new autocomplete needs to be reprinted
                    if lastAutocomplete != currentAutocomplete[1:]:
                        replaceString += colored(currentAutocomplete + '\b' * len(currentAutocomplete), autocompleteColor)
                    # autocomplete option remains the same, only the deleted character needs to be reprinted (!! IF the autocomplete actually exists)
                    elif currentAutocomplete:
                        replaceString += colored(currentAutocomplete[0] + '\b', autocompleteColor)

                    # printing it all in one go for smoother experience
                    print(replaceString, end='', flush=True)

                else:
                    # removing the tail end of the string (after the backspace) and the previous autocomplete
                    replaceString = ' ' * (len(string) - stringPos + 1) + ' ' * len(lastAutocomplete) + '\b' * len(lastAutocomplete) + '\b' * (len(string) - stringPos + 2)

                    # re-adding tail end without deleted character
                    replaceString += colored(string[stringPos - 1:], inputColor)

                    # adding new autocomplete option
                    replaceString += colored(currentAutocomplete, autocompleteColor)

                    # returning to actual position in string
                    replaceString += '\b' * (len(string) - stringPos + 1 + len(currentAutocomplete))

                    # printing it all in one go for smoother experience
                    print(replaceString, end='', flush=True)

                stringPos -= 1

        elif char not in [key.UP, key.DOWN, '\n'] and ASCIICTRL < ord(char):
            # treating characters being added at the very end separately, since it functions differently
            if stringPos == len(string) - 1: 
                replaceString = ""
                
                # autocomplete option has been changed, therefore the previous autocomplete is cleared
                if lastAutocomplete[1:] != currentAutocomplete:
                    replaceString += ' ' * len(lastAutocomplete) + '\b' * len(lastAutocomplete)

                # printing the typed character 
                replaceString += colored(char, inputColor)

                # autocomplete option has been changed, therefore the new autocomplete needs to be printed
                if lastAutocomplete[1:] != currentAutocomplete:
                    replaceString += colored(currentAutocomplete, autocompleteColor) + '\b' * len(currentAutocomplete)

                # printing it all in one go for smoother experience
                print(replaceString, end='', flush=True)

            else:
                # for priting the string from where the character was added, then the new autocomplete 
                replaceString = colored(string[stringPos:], inputColor) + colored(currentAutocomplete, autocompleteColor)

                # clearing the previous autocomplete option if it's longer than the current one plus the new character added
                if len(currentAutocomplete) + 1 < len(lastAutocomplete):
                    lengthDiff = len(lastAutocomplete) - len(currentAutocomplete) - 1
                    replaceString += ' ' * lengthDiff + '\b' * lengthDiff

                # returning to current position in string
                replaceString += '\b' * (len(string) - stringPos - 1 + len(currentAutocomplete))

                # printing it all in one go for smoother experience
                print(replaceString, end='', flush=True)

            stringPos += 1

        lastAutocomplete = currentAutocomplete

def moveCursor(x: int, y: int):
    """Function for moving the cursor to a different position in the console.
    Both first line and first column are at position 1.

    Args:
        x (int): line in console (characters).
        y (int): column in console (characters).

    """

    sys.stdout.write("\033[%d;%dH" % (max(x, 0), max(y, 0)))

# clear screen function
cls = lambda: os.system('cls' if os.name=='nt' else 'clear')

def setTitle(title: str): 
    """Sets the title of the console window.

    Args:
        title (str): the title for the window.
    
    """

    try:
        if os.name=='nt':
            os.system(f'title {title}')  
        else:
            sys.stdout.write(f"\x1b]2;{title}\x07")
    except:
        pass

def lowercaseKey(key: str):
    """Transforms a key to lowercase without affecting multi-character keys like the arrows.

    Args:
        key (str): key to convert.

    Returns:
        str: key converted to lowercase.
        
    """

    if key is None:
        return None

    return key.lower() if len(key) == 1 else key

def readThreadFunc(keys: Queue[str], stop: list[str], lowercase: bool = True):
    """Function for running a non-blocking reading thread.
    Ctrl+C interrupt will be ignored.
    
    Args:
        keys (Queue[str]): a queue for the keys read from keyboard.
        stop (list[str]): list of keys to stop running on (after adding to keys queue).
        lowercase (bool): transform all read keys to lowercase.
    
    """

    while True:
        try:
            command = readkey()
            
            if lowercase:
                command = lowercaseKey(command)
        
        # ignoring ctrl+c interrupt
        except KeyboardInterrupt:
            command = key.CTRL_C

        keys.put(command)

        if command in stop:
            break

def stripANSIfromText(text: str):
    """Strips ANSI escape codes from text (such as the codes for writing to console in different colors, or moving the cursor to specific coordinates).
    
    Args:
        text (str): text to be stripped of ANSI escape codes.

    Returns:
        str: text stripped of ANSI escape codes.

    """
    # regular expression for ANSI escape codes
    ansiEscape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')

    return ansiEscape.sub('', text)

def splitText(text: str, width: int):
    """Splits text with ANSI control code sequences into shorter lines.
            
    Args:
        text (str): the text to be split into multiple lines.
        width (int): the maximum width of each line 

    Returns:
        list[str]: the list of lines, split from the original text.

    """ 
    textLines = []
    for line in text.split('\n'):
        # empty lines are transformed into empty lists by wrap
        # adding empty strings this way allows using newlines 
        # to create additional empty space after the text
        if not line or line.isspace():
            textLines += [""]
        # otherwise, keep splitting line until it's not too long
        else:
            splitLine = [line]
            while any(width < len(stripANSIfromText(line)) for line in splitLine):
                for pos in range(len(splitLine)):
                    ansiLen  = len(splitLine[pos][:width]) - len(stripANSIfromText(splitLine[pos][:width]))
                    if width < len(stripANSIfromText(splitLine[pos])):
                        # splitting line at width, ignoring ansi codes until width position
                        splitLine = splitLine[:pos] + [splitLine[pos][:width + ansiLen], splitLine[pos][width + ansiLen:]] + splitLine[pos + 1:]

            textLines += splitLine

    return textLines

def waitForEnter():
    """Waits for the enter key to be pressed (for "Press enter to continue" messages)."""
    while not readkey() == key.ENTER:
        pass
