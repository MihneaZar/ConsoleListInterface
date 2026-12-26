from ConsoleListInterface._cli_utils import moveCursor, lowercaseKey, waitForEnter, cls, setTitle, autocomplete, readThreadFunc, splitText, stripANSIfromText
from typing import Callable, Any, Optional, Union
from readchar import readkey, key
from math import ceil as roundup
from queue import Queue, Empty
from termcolor import colored
from inspect import signature
from threading import Thread
from time import sleep
import cursor
import os

DEFAULTHELP = """
This is a help page example.

Controls:
    - arrow keys -> moving between items in the list.
    - character  -> move cursor to the next item which starts with character.
    - ctrl+f     -> search for the next item which contains string.
    - '\\'        -> find next item that contains string.
    - enter      -> choose selected item.
    - ctrl+n     -> create new list item.
    - ctrl+r     -> rename selected item.
    - delete     -> delete selected item.
    - '='/'-'    -> increase/decrease length of item names before they are cut off.
    - '?'        -> display current help page.
    - escape     -> quit application.
""" 

class ConsoleListInterface:
    """Class for interacting with the console list, an interface for selecting and searching in a list printed to the console.
    
    The default commands are explained in the DEFAULTHELP help page.
    Special commands (enter, escape) can be changed through the specialCommands parameter. 

    While in most cases it would make more sense for the list items to be sorted, they do not have to be.
    The list can have repeat values, next to each other or otherwise.
    Any newlines in item names are ignored because they cause undefined behaviour.

    Important note: All commands are changed to and treated in lowercase, to avoid confusion.
    """

    # the ( -> /    ) before list items
    _SPACESBEFORE = 4 

    # the minimum width of item names
    _MINNAMEWIDTH = 8

    # the commands recognized by default by the interface
    # the interface will ignore them if they are passed to the specialCommands list
    # and they can be rebound to other keys through the rebindCommands dictionary
    _INTERNALCOMMANDS = [key.UP, key.DOWN, key.LEFT, key.RIGHT, key.CTRL_F, '\\', key.CTRL_N, key.CTRL_R, key.DELETE, '=', '-', '?']


    # for the 'limits' parameter
    TOP    = "top"
    BOTTOM = "bottom"
    LEFT   = "left"
    RIGHT  = "right"

    class UnknownTopTextFormatError(Exception):
        """Error for wrong format of 'text' in 'setTopText'."""


    @staticmethod
    def getInternalCommands():
        """Get the list of ConsoleListInterface internal commands.

        Returns:
            list[str]: the list of internal commands
        
        """
        return ConsoleListInterface._INTERNALCOMMANDS


    def defaultPrintFunc(item: str, maxNameWidth: int, itemColor: Union[str, tuple[int, int, int]]):
        """Default printing function for item names.

        Args:
            item (str): the full name of the item.
            maxNameWidth (int): the total number of characters that the printed name can have (otherwise it will get cut-off).
            itemColor (str | (int, int, int)): the color for the list items.
                                               If string, must be compatible with termcolor.colored.
                                               If int tuple, it will be the RGB values.

        Returns:
            str: the truncated name.

        """
        if len(item) <= maxNameWidth:
            itemName = colored(item, itemColor)
        else:
            itemName = colored(item[:maxNameWidth - 1] + '-', itemColor)

        return itemName


    def __init__(self, items: list[str] = [], specialCommands: list[str] = [key.ENTER, key.ESC], rebindCommands: dict[str, str] = {}, startPos: int = 0, limits: dict[str: int] = None, 
                 shownColumns: int = 3, printFunc: Callable[[str, int, Union[str, tuple[int, int, int]]], int] = defaultPrintFunc, helpPage: str = DEFAULTHELP, disableHelp: bool = False, 
                 topTextColor: Union[str, tuple[int, int, int]] = 'light_grey', itemColor: Union[str, tuple[int, int, int]] = 'light_grey', pointerColor: Union[str, tuple[int, int, int]] = 'light_grey',
                 helpSearchColor: Union[str, tuple[int, int, int]] = 'light_grey', edgeColor: Optional[Union[str, tuple[int, int, int]]] = None, bgColor: Union[str, tuple[int, int, int]] = 'on_black', 
                 dontPrintList: bool = False, clearOnPrintList=True, supressColorWarning: bool = False):
        """Intializes console interface.

        Args:
            items (list[str]): complete list of selectable items.
            
            specialCommands (list[str]): the commands that will be outputted from the 'interact' method; if empty, method will be stuck in an infite loop.
                                         Additionally, internal commands passed in this list will be ignored by the interface and returned by the 'interact' method.

            rebindCommands (str: str): dictionary for rebinding internal commands to other keys (e.g. rebindCommands[key.CTRL_F] = key.CTRL_S will bind searching by string to ctrl+s instead of ctrl+f). 
                                      Binding multiple commands to the same key will lead to only one of them being detected.

            startPos (int): current position in list, by default the first element.

            limits (str: int): set the top, bottom, left, and/or right limit of the interface (instead of 1 to os.get_terminal_size()). Use the TOP, BOTTOM, LEFT, and RIGHT class properties.
                               If BOTTOM is set, the interface will not resize its height when window changes size.
                               If TOP is set, the interface will not resize its height when window changes size.

            shownColumns (int): number of columns to be shown at a time in the console (by default 3).

            printFunc ((str, int, str | (int, int, int)) -> str): custom function for printing the item names.
                                                                  If it has one parameter, it is just the item to be printed.
                                                                  If it has two parameters, the second one is the maximum name width before cut-off.
                                                                  If it has three parameters, the third one is the color for the list items.

            helpPage (str): user instructions for all application commands.

            disableHelp (bool): disable the "Type '?' for help page." message and help page printing.

            topTextColor (str | (int, int, int)): the color for the text displayed above the list (the default is the standard console light grey).
                                                  If string, must be compatible with termcolor.colored.
                                                  If int tuple, it will be the RGB values.

            itemColor (str | (int, int, int)): the color for the list items (the default is the standard console light grey).
                                               If string, must be compatible with termcolor.colored.
                                               If int tuple, it will be the RGB values.

            pointerColor (str | (int, int, int)): the color for the '->' pointer (the default is the standard console light grey).
                                                  If string, must be compatible with termcolor.colored.
                                                  If int tuple, it will be the RGB values.
                                                  
            helpSearchColor (str | (int, int, int)): the color for the help-page and search messages (the default is the standard console light grey).
                                                    If string, must be compatible with termcolor.colored.
                                                    If int tuple, it will be the RGB values.

            edgeColor (str): color of the edge around the console interface. If edgeColor is given, the edges will be drawn, and 'limits' will refer to the edges instead.
                             If string, must be compatible with termcolor.colored.
                             If int tuple, it will be the RGB values.

            bgColor (str | (int, int, int)): the color for the background (the default is the standard console black).
                                             If string, must be compatible with termcolor.colored highlight (on_{color}).
                                             If int tuple, it will be the RGB values.
                                             Note: the ConsoleListInterface will only apply bgColor to what it prints, not the entire console.

            clearOnPrintList (bool): set False to avoid clearing the screen when printing the list of items.
        
            dontPrintList (bool): set True to stop the list from being printed on __init__.

            supressColorWarning (bool): set this to True if the 'grey' color option prints visibly in the terminal, in order to supress the warning for it.

        Returns:
            ConsoleListInterface object.

        """
        if limits is None:
            limits = {}

        # difference between RIGHT and LEFT must be at least _SPACESBEFORE + _MINNAMEWIDTH
        if self.LEFT in limits and self.RIGHT in limits and not (self._SPACESBEFORE + self._MINNAMEWIDTH <= limits[self.RIGHT] - limits[self.LEFT]):
            raise Exception(f"Width of interface must be at least {self._SPACESBEFORE + self._MINNAMEWIDTH}.")

        # difference between BOTTOM and TOP must be at least 3 (one item + "Type '?' for help page." message)
        if self.TOP in limits and self.BOTTOM in limits and not (3 <= limits[self.BOTTOM] - limits[self.TOP]):
            raise Exception(f"Height of interface must be at least 3.")

        if self.LEFT not in limits:
            limits[self.LEFT] = 1
        if self.TOP not in limits:
            limits[self.TOP] = 1

        # testing param no. for the printFunc function
        paramNo = len(signature(printFunc).parameters) 
        if not (1 <= paramNo and paramNo <= 3):
            raise Exception("Wrong number of parameters for the printFunc function.")

        # termcolor grey is actually just black
        if not supressColorWarning and "grey" in [topTextColor, itemColor, helpSearchColor, edgeColor]:
            cls()
            moveCursor(0, 0)
            print("ConsoleListInterface.__init__ warning: termcolor 'grey' may not be visible in the terminal.")
            print("Consider changing it to 'light_grey' - the standard color of text in terminal.")
            print("Otherwise, use 'supressColorWarning=True' to supress this warning.\n")
            print("Press enter to continue.\n")
            waitForEnter()

        # bgColor is on_{color}
        if bgColor and not bgColor.startswith("on_"):
            cls()
            moveCursor(0, 0)
            print("ConsoleListInterface.__init__ warning: bgColor parameter should be in the 'on_{color}' format.\n")
            print("Press enter to continue.\n")
            waitForEnter()

        if items == None:
            items = []

        self._topText = [""]

        self._limits = limits

        # adding space for edge
        if edgeColor:
            self._limits[self.TOP]  += 1
            self._limits[self.LEFT] += 1

        self._consoleRight   = (os.get_terminal_size()[0] if self.RIGHT not in limits else limits[self.RIGHT]) - (edgeColor is not None)   # adding space for edge
        self._consoleBottom  = (os.get_terminal_size()[1] if self.BOTTOM not in limits else limits[self.BOTTOM]) - (edgeColor is not None) # adding space for edge
        self._itemsPerColumn = max(self._consoleBottom - 2 - len(self._topText) + 1 - self._limits[self.TOP] + 1 - self._limits[self.TOP] + 1, 1) # help page message, then startPrintLine

        self._separateInteractionPos = max(self._consoleBottom // 2 - 4, 0)
        
        self._shownColumns = shownColumns
        self._maxNameWidth = self._consoleRight // self._shownColumns - self._SPACESBEFORE - 1

        self._column = (startPos) // self._itemsPerColumn + 1
        self._line   = (startPos) % self._itemsPerColumn + 1
        
        self._leftmostColumn = max(self._column - self._shownColumns + 1, 1)

        self._items           = [item.replace('\n', '') for item in items] # accidental '\n' fucks up printing
        self._specialCommands = [lowercaseKey(command) for command in specialCommands]
        self._commandBind     = {command: (command if command not in rebindCommands else lowercaseKey(rebindCommands[command])) for command in self._INTERNALCOMMANDS}
        self._actualCommands  = self._commandBind.values() # all the values that internal commands are bound to
        self._printFunc       = printFunc
        self._edgeColor = edgeColor
        self._helpPage        = helpPage.split("\n")
        self._disableHelp     = disableHelp
        self._topTextColor    = topTextColor
        self._itemColor       = itemColor
        self._pointerColor    = pointerColor
        self._bgColor         = bgColor
        self._helpSearchColor = helpSearchColor
        self._clearOnPrintList = clearOnPrintList

        self._totalColumns      = roundup(len(self._items) / self._itemsPerColumn)
        self._lastColumnHeight  = len(self._items) % self._itemsPerColumn

        if self._lastColumnHeight == 0:
            self._lastColumnHeight = self._itemsPerColumn
                        
        if not self._items:
            self._totalColumns     = 1
            self._lastColumnHeight = 1

        self._searchStr = None # saved search string for repeated searches

        cursor.hide()

        if not dontPrintList:
            self.printList()


    def _getPos(self):
        """Calculates the absolute position in the list based on the current line and column.
        
        Returns:
            int: position in the list of items.

        """
        return (self._column - 1) * self._itemsPerColumn + self._line - 1

    def _printEdges(self):
        """Prints the edges of the interface."""
        # guard for no edgeColor selected, just in case
        if not self._edgeColor:
            return

        width  = self._consoleRight - self._limits[self.LEFT] + 1
        moveCursor(self._limits[self.TOP] - 1, self._limits[self.LEFT] - 2)
        print(colored('┌' + width * '─' + '┐\n', self._edgeColor))
        for line in range(self._limits[self.TOP], self._consoleBottom + 1):
            moveCursor(line, self._limits[self.LEFT] - 2)
            print(colored('│', self._edgeColor) + width * colored(' ', on_color=self._bgColor) + colored('│\n', self._edgeColor), end='')
        moveCursor(self._consoleBottom + 1, self._limits[self.LEFT] - 2)
        print(colored('└' + width * '─' + '┘', self._edgeColor), end='')

    def _updateSize(self):
        """Update console size when window size is changed.
        
        Returns:
            bool: True if size was changed, False otherwise.

        """


        
        # console size has been changed on at least one dimension without limit
        changedSize = False

        # console width has been changed and RIGHT is not in self._limits
        if self.RIGHT not in self._limits and self._consoleRight != os.get_terminal_size()[0] - (self._edgeColor is not None):
            self._consoleRight = os.get_terminal_size()[0] - (self._edgeColor is not None)
            changedSize = True

        # console height has been changed and BOTTOM is not in self._limits
        if self.BOTTOM not in self._limits and self._consoleBottom != os.get_terminal_size()[1] - (self._edgeColor is not None):
            self._consoleBottom = os.get_terminal_size()[1] - (self._edgeColor is not None)
            changedSize = True

        if changedSize:
            # saving position
            currPos = self._getPos()

            self._itemsPerColumn = max(self._consoleBottom - 2 - len(self._topText) + 1 - self._limits[self.TOP] + 1, 1) # help page message, then startPrintLine
            self._separateInteractionPos = max(int(self._consoleBottom / 2) - 4, 0)
            
            self._totalColumns     = roundup(len(self._items) / self._itemsPerColumn)
            self._lastColumnHeight = len(self._items) % self._itemsPerColumn

            if self._lastColumnHeight == 0:
                self._lastColumnHeight = self._itemsPerColumn
                            
            if not self._items:
                self._totalColumns     = 1
                self._lastColumnHeight = 1

            self._maxNameWidth = self._consoleRight // self._shownColumns - self._SPACESBEFORE - 1
            # self._shownColumns = self._consoleRight // (self._SPACESBEFORE + self._maxNameWidth)

            if self._shownColumns <= (self._column - self._leftmostColumn):
                self._leftmostColumn = self._column - self._shownColumns + 1

            # returning to saved position
            self.updatePos(currPos)

        return changedSize


    def printList(self):
        """Printing the items of the list that are currently in focus.
        
        As long as all printing outside a ConsoleListInterface is done through the separateInteraction function, 
        the interface will reprint the list automatically.
        """

        if self._clearOnPrintList:
            cls()

        # printing edge
        if self._edgeColor:
            self._printEdges()

        for pos in range(len(self._topText)):
            moveCursor(self._limits[self.TOP] + pos, self._limits[self.LEFT] + (self._edgeColor is not None)) # moving top text right once if there are edges
            print(colored(self._topText[pos], self._topTextColor, self._bgColor))

        focusItems = self._items[(self._leftmostColumn - 1) * self._itemsPerColumn:]

        printColumn = 1
        printLine   = 1

        paramNo = len(signature(self._printFunc).parameters) # calling _printFunc with the appropriate number of parameters
        for item in focusItems:
            if self._shownColumns < printColumn:
                break
        
            moveCursor(printLine + len(self._topText) - 1 + self._limits[self.TOP] - 1, (printColumn - 1) * (self._SPACESBEFORE + self._maxNameWidth) + self._limits[self.LEFT])

            if paramNo == 1:
                item = f'    {self._printFunc(item)}'
            elif paramNo == 2:
                item = f'    {self._printFunc(item, self._maxNameWidth)}'
            elif paramNo == 3:
                item = f'    {self._printFunc(item, self._maxNameWidth, self._itemColor)}'

            print(colored(item, on_color=self._bgColor))
            
            printLine += 1
            if self._itemsPerColumn < printLine:
                printColumn += 1
                printLine    = 1

        if not self._disableHelp:
            moveCursor(self._consoleBottom, self._limits[self.LEFT])
            print(colored(f"Type '{self._commandBind['?']}' for help page.", self._helpSearchColor, self._bgColor), end='', flush=True)

    def interact(self, reprintList: bool = False) -> tuple[str, int]:
        """Interacting with the interface, until a special command is issued.

        Args:
            reprintList (bool): whether to reprint the list before the loop (if the console has been cleared by something other than this interface).

        Returns:
            tuple(str, int): the special command selected and the current position in list. 

        """

        cursor.hide()

        if reprintList:
            self.printList()

        keys = Queue()

        # using a thread for reading keys so that, in parallel, the interface size can be updated if console size is changed
        readkeyThread = Thread(target=readThreadFunc, args=(keys, self._specialCommands + [self._commandBind[key.CTRL_N], self._commandBind[key.CTRL_R], self._commandBind[key.CTRL_F]]))
        readkeyThread.start()

        while (True):
            moveCursor(self._line + len(self._topText) - 1 + self._limits[self.TOP] - 1, (self._column - self._leftmostColumn) * (self._SPACESBEFORE + self._maxNameWidth) + self._limits[self.LEFT] + 1)
            print(colored("->", self._pointerColor, self._bgColor))
            # print(f'{self._line + len(self._topText) - 1 + self._limits[self.TOP] - 1} {(self._column - self._leftmostColumn) * (self._SPACESBEFORE + self._maxNameWidth) + self._limits[self.LEFT]}') # debugging, current line and column in console
            # print(f'{self._line} {self._column}')           # debugging, current line and column in list
            # print(f'{self._column} {self._leftmostColumn}')   # debugging, current column and leftmost column
            # print(self._getPos())                           # debugging, current position in list
            moveCursor(self._line + len(self._topText) - 1 + self._limits[self.TOP] - 1, (self._column - self._leftmostColumn) * (self._SPACESBEFORE + self._maxNameWidth) + self._limits[self.LEFT] + 1)

            try:
                command = keys.get(block=False)
            except Empty:
                if self._updateSize():
                    self.printList()

                continue

            
            # special command was issued
            if command in self._specialCommands:
                readkeyThread.join()
                return command, self._getPos()


            # searching by first character in item names
            if command not in self._actualCommands:
                first_letter = command.lower()
                current_position = self._getPos()
                new_position = next((i for i in range(len(self._items)) if self._items[i].lower().startswith(first_letter) and i > current_position), 
                                next((i for i in range(len(self._items)) if self._items[i].lower().startswith(first_letter)), current_position))


                if new_position != current_position:
                    print(colored("  ", on_color=self._bgColor))

                    self.updatePos(new_position)
                
                continue

            # searching by string in item names
            if command in [self._commandBind[key.CTRL_F], self._commandBind['\\']]:
                reprint = False
                if command == self._commandBind[key.CTRL_F]:
                    # stop command thread
                    readkeyThread.join()

                    # using autocomplete for the ctrl+f search function
                    searchStr = self.separateInteraction(function=lambda: autocomplete(self._items, prompt=colored("String to search by: ", self._helpSearchColor), exitOnEsc=True), showCursor=True)
                    self._searchStr = searchStr.lower() if searchStr else "" # since autocomplete can return None when esc is pressed
                    
                    reprint = True

                    # restart command thread
                    readkeyThread = Thread(target=readThreadFunc, args=(keys, self._specialCommands + [self._commandBind[key.CTRL_N], self._commandBind[key.CTRL_R], self._commandBind[key.CTRL_F]]))
                    readkeyThread.start()

                if self._searchStr and not self._searchStr.isspace():
                    current_position = self._getPos()
                    new_position = next((i for i in range(len(self._items)) if self._searchStr in self._items[i].lower() and i > current_position), 
                                    next((i for i in range(len(self._items)) if self._searchStr in self._items[i].lower()), current_position))

                    if new_position != current_position:
                        print(colored("  ", on_color=self._bgColor))

                        self.updatePos(new_position)
                
                    
                if reprint:
                    self.printList()

                continue
            

            # arrowkeys for moving within list
            if command == self._commandBind[key.UP]:
                print(colored("  ", on_color=self._bgColor))

                self._line -= 1
                if self._line < 1:
                    self._line = self._itemsPerColumn if self._column < self._totalColumns else self._lastColumnHeight

                continue

            if command == self._commandBind[key.DOWN]:
                print(colored("  ", on_color=self._bgColor))

                self._line += 1
                if self._itemsPerColumn < self._line or (self._column == self._totalColumns and self._lastColumnHeight < self._line):
                    self._line = 1

                continue
                
            if command == self._commandBind[key.LEFT]:
                print(colored("  ", on_color=self._bgColor))

                self._column -= 1

                if self._column < self._leftmostColumn and 1 <= self._column:
                    self._leftmostColumn -= 1
                    self.printList()

                if self._column < 1:
                    self._column = self._totalColumns
                    if self._shownColumns < self._column:
                        self._leftmostColumn = self._totalColumns - self._shownColumns + 1
                        self.printList()
                    
                    # went to the last column from a position lower than its height
                    if self._lastColumnHeight < self._line:
                        self._line = self._lastColumnHeight
                
                continue
                
            if command == self._commandBind[key.RIGHT]:
                print(colored("  ", on_color=self._bgColor))

                self._column += 1

                if self._totalColumns < self._column:
                    self._column = 1
                    if 1 < self._leftmostColumn:
                        self._leftmostColumn = 1
                        self.printList()

                if self._shownColumns <= (self._column - self._leftmostColumn):
                    self._leftmostColumn += 1
                    self.printList()

                # went to the last column from a position lower than its height
                if self._column == self._totalColumns and self._lastColumnHeight < self._line:
                    self._line = self._lastColumnHeight
                
                continue

            
            # adding new list item
            if command == self._commandBind[key.CTRL_N]:
                self._items.append(self.separateInteraction(function=lambda: input("Type name of new element:\n"), showCursor=True))
                self.updateList(self._items)
                self.printList()

                # updating position to last element, which is where the new one will be
                self.updatePos(len(self._items) - 1)

                readkeyThread.join()

                # returns command and the position of the new item
                return command, self._getPos()

            # renaming selected item
            if command == self._commandBind[key.CTRL_R]:
                if not self._items:
                    continue

                pos = self._getPos()
                newName = self.separateInteraction(function=lambda: input(f"Rename '{self._items[pos]}' to (or leave empty to cancel): "), showCursor=True)
                
                if newName and not newName.isspace():
                    self._items[pos] = newName
                    self.printList()

                    readkeyThread.join()

                    # returns command and the position of the renamed item
                    return command, pos

            # deleting selected item
            if command == self._commandBind[key.DELETE]:
                if not self._items:
                    continue

                pos = self._getPos()
                delete = self.separateInteraction(message=colored(f"Type 'y' to remove '{self._items[pos]}'.", self._helpSearchColor, self._bgColor), function=readkey)
                
                if delete == 'y':
                    self._items.pop(pos)
                    self.updateList(self._items)
                    self.printList() 

                    # returns command and the position of the deleted item in the non-updated list
                    # ONLY if it actually deletes
                    return command, pos

            # making item names longer
            if command == self._commandBind['='] and 1 < self._shownColumns:
                # changing the width of item names to maximum possible if we have one less column
                self._shownColumns -= 1
                self._maxNameWidth  = self._consoleRight // self._shownColumns - self._SPACESBEFORE - 1

                if self._shownColumns <= (self._column - self._leftmostColumn):
                    self._leftmostColumn += 1

                self.printList()

                continue

            # making item names shorter
            if command == self._commandBind['-']:
                # changing the width of item names to leave space for one additional column
                newMaxNameWidth = self._consoleRight // (self._shownColumns + 1) - self._SPACESBEFORE - 1
                # checking that the **new** max width is at least equal to the minimum allowed
                if self._MINNAMEWIDTH <= newMaxNameWidth:
                    self._shownColumns += 1
                    self._maxNameWidth  = newMaxNameWidth

                    # only reprint if the max width has actually been changed
                    self.printList()

                continue

            # printing help page
            if not self._disableHelp and command == self._commandBind['?']:
                cls()
                if self._edgeColor:
                    self._printEdges()
                for pos in range(len(self._helpPage)):
                    moveCursor(self._limits[self.TOP] + pos, self._limits[self.LEFT])
                    print(colored(self._helpPage[pos], on_color=self._bgColor))
                moveCursor(self._limits[self.TOP] + len(self._helpPage), self._limits[self.LEFT])
                print(colored("Press enter to continue.", on_color=self._bgColor))
                waitForEnter()
                cls()
                self.printList()

                continue

    def separateInteraction(self, message: Optional[str] = None, function: Optional[Callable[[Any], Any]] = None, functionArgs: Optional[Any] = None, 
                            startAtTop: bool = False, printEdges: bool = True, showCursor: bool = False, waitInsteadOfEnter: Optional[float] = None):
        """This method is for user interaction separate from the list interface.
        Once finished, it will reprint the list.
        
        Args:
            message (str): message to print.
            function (Any -> Any): function for interaction.
            functionArgs (Any): arguments for function.
            startAtTop (bool): instead of starting at _separateInteractionPos, the printing starts at the top of the console.
            printEdges (bool): print the edges (if edgeColor is set) before starting the interaction.
            showCursor (bool): show cursor during interaction.
            waitInsteadOfEnter (float): for interactions that are only a message, wait this many seconds before returning to the list interface.

        """
    
        cls() 

        if printEdges and self._edgeColor:
            self._printEdges()

        if showCursor and function:
            cursor.show()
        
        if startAtTop:
            if printEdges:
                top  = self._limits[self.TOP]
                left = self._limits[self.LEFT] + (self._edgeColor is not None)
            else: 
                top  = 0
                left = 0
        else:
            top = self._separateInteractionPos
            left = self._limits[self.LEFT] + (self._edgeColor is not None)

            # if not printing edges when there are edges, move left and up to where the edge would be 
            if not printEdges and self._edgeColor:
                left -= 2 
        
        moveCursor(top, left)

        if message:
            if self.RIGHT in self._limits or printEdges:
                splitMessage = splitText(message, self._consoleRight - self._limits[self.TOP])
                for pos in range(len(splitMessage)):
                    moveCursor(top + pos, left)
                    print(colored(splitMessage[pos], on_color=self._bgColor))

                # moving position for "Press enter to continue." message or function
                moveCursor(top + len(splitMessage), left)
            else:
                print(message)
            
            if not function:
                if not waitInsteadOfEnter:
                    print(colored("Press enter to continue.", on_color=self._bgColor))
                    waitForEnter()
                
                else:
                    sleep(waitInsteadOfEnter)

        functionReturn = None

        if function:
            if functionArgs:
                functionReturn = function(functionArgs)

            else:
                functionReturn = function()

        self.printList()

        cursor.hide()

        return functionReturn


    def getInteractionPos(self):
        """Returns the position for interactions.
        Useful for interactions with functions which require more than one line, when there are edges or there is a left limit 
        """
        return self._separateInteractionPos
    
    def getItems(self):
        """Returns the current list of items.
        Especially useful if ctrl+n, ctrl+r and delete are kept as internal commands.
        """

        return self._items


    def updateList(self, newItems: list[str], dontPrintList: bool = False):
        """Update interface list.

        Args:
            newItems (list[str]): the new list of selectable items.
            dontPrintList (bool): set to True to not reprint list after update.

        """

        self._items = [item.replace('\n', '') for item in newItems] # accidental '\n' fucks up printing

        self._totalColumns     = roundup(len(self._items) / self._itemsPerColumn)
        self._lastColumnHeight = len(self._items) % self._itemsPerColumn

        if self._lastColumnHeight == 0:
            self._lastColumnHeight = self._itemsPerColumn
                        
        if not self._items:
            self._totalColumns     = 1
            self._lastColumnHeight = 1

        # in case the previous position is now outside the list 
        if self._itemsPerColumn < self._line:
            self._line = self._itemsPerColumn
        else:
            if (self._column == self._totalColumns and self._lastColumnHeight < self._line):
                self._line = self._lastColumnHeight

        if not dontPrintList:
            self.printList()

    def updatePos(self, newPos: int):
        """Manually change position in list, and reprints it if needed.

        Args:
            newPos (int): the new position of the arrow (will be forced to 0...len(self._items), so update list first).

        """

        moveCursor(self._line + len(self._topText) - 1 + self._limits[self.TOP] - 1, (self._column - self._leftmostColumn) * (self._SPACESBEFORE + self._maxNameWidth) + self._limits[self.LEFT] + 1)
        print(colored("  ", on_color=self._bgColor))

        if newPos < 0:
            newPos = 0

        if len(self._items) <= newPos:
            newPos = len(self._items) - 1 if self._items else 0 

        self._column = newPos // self._itemsPerColumn + 1
        self._line   = newPos % self._itemsPerColumn + 1

        savedLeftMost = self._leftmostColumn
        
        self._leftmostColumn = max(self._column - self._shownColumns + 1, 1)

        if savedLeftMost != self._leftmostColumn:
            self.printList()
        
        moveCursor(self._line + len(self._topText) - 1 + self._limits[self.TOP] - 1, (self._column - self._leftmostColumn) * (self._SPACESBEFORE + self._maxNameWidth) + self._limits[self.LEFT] + 1)
        print(colored("->", self._pointerColor, self._bgColor))


    def setTopText(self, text = Union[str, list[list[str]]], dontPrintList: bool = False):
        """Set text to be displayed above the list.
        Important note: if 'text' is string, then the text will be split into multiple lines with the 'splitText' function.
        Unfortunately, if the text uses ANSI escape codes (such as the ones for showing colored text), 'splitText' will most likely split it wrong.
        Therefore, for text with long lines which will likely need to be wrapped before the edge, it is preferable to use the other option for 'text',
        explained bellow.

        Args:
            text (str | list[list[str]]): text to be displayed. If string, it will be split by the newline characters, then split further with 'splitText'.
                                          If list[list[str]], each list[str] represents a line (all newlines will be stripped).
                                          Each string in the sublist should be a non-splitable string of characters, such as a single word,
                                          one or more words using the same ANSI escape code sequence, etc.
                                          Note that no extra characters (including spaces) will be added between the strings.
                                          Each empty list within the primary list is treated as a newline character.
                                          This will ensure that, even wrapped, the text retains its colors and it doesn't split words in the middle.


            dontPrintList (bool): will stop this function from reprinting list,
                                  to avoid some unnecessary reprints.
         
        """
        # first, update the size of the console (for if window size was changed)
        self._updateSize()

        # guard for text=None for whatever reason
        if not text:
            text = ""

        # save position
        currPos = self._getPos()

        width = self._consoleRight - self._limits[self.TOP]

        # text is given as a simple string
        if isinstance(text, str):
            # top text will be a list of lines to be placed at the top of the interface
            self._topText = splitText(text, width)   

        # text is given as list[list[str]]
        elif isinstance(text, list) and (text == [] or isinstance(text[0], list)):
            topText = []
            for line in text:
                if not line:
                    topText += [""]
                    continue
                
                currLines = [""]
                for string in line:
                    # removing newlines
                    string = string.replace('\n', '')
                    # if the combined length of the last line added and the current string (ignoring ANSI) is smaller or equal to width
                    if len(stripANSIfromText(currLines[-1] + string)) <= width:
                        currLines[-1] += string
                    # otherwise, create a new line
                    else:
                        currLines.append(string)

                topText += currLines

            self._topText = topText

        # throw error, just in case
        else:
            raise self.UnknownTopTextFormatError

        self._topText += [""] # forcing an extra line so that topText and the list items don't overlap  
        
        self._itemsPerColumn = max(self._consoleBottom - 2 - len(self._topText) + 1 - self._limits[self.TOP] + 1, 1) # help page message, then startPrintLine

        # revert to position
        self.updatePos(currPos)
        
        if not dontPrintList:
            self.printList()

    def setTitle(self, title = str):
        """Set title for the terminal console.
        
        Args:
            title (str): title for the terminal console.

        """
        setTitle(title)

    def configure(self, specialCommands: list[str] = None, rebindCommands: dict[str, str] = None, limits: dict[str: int] = None, shownColumns: int = None, printFunc: Callable[[str, int, Union[str, tuple[int, int, int]]], int] = None,  
                  helpPage: str = None, topTextColor: Union[str, tuple[int, int, int]] = None, itemColor: Union[str, tuple[int, int, int]] = None, pointerColor: Union[str, tuple[int, int, int]] = None, edgeColor: Union[str, tuple[int, int, int]] = None, 
                  bgColor: Union[str, tuple[int, int, int]] = None, helpSearchColor: Union[str, tuple[int, int, int]] = None, clearOnPrintList: bool = None, dontPrintList: bool = False, supressColorWarning: bool = False):
        """Change one or more of the configurable functionalities.

        Args:
            specialCommands (list[str]): new list of special commands, which will overwrite the original special commands list.

            rebindCommands (str: str): dict[str, str]: dictionary for rebinding internal commands (commands not in rebindCommands remain untouched).

            limits (str: int): set the top, bottom, left, and/or right limit of the interface (instead of 1 to os.get_terminal_size()). Use the TOP, BOTTOM, LEFT, and RIGHT class properties.
                               If BOTTOM is set, the interface will not resize its height when window changes size.
                               If TOP is set, the interface will not resize its height when window changes size.
                               Only the limits that appear in this parameter will be changed.

            shownColumns (int): change the number of columns to be shown at a time in the console programmatically.
                                Important note: by default, the user can increase and decrease the number of columns with the '+' and '-' keys respectively.
                                '+' and '-' can be ignored as commands by adding them to the special commands.

            printFunc ((str, int, str | (int, int, int)) -> str): the new custom function for printing the item names.
                                                                  If it has one parameter, it is just the item to be printed.
                                                                  If it has two parameters, the second one is the maximum name width before cut-off.
                                                                  If it has three parameters, the third one is the color for the list items.
                                                                  Reset the printing function by configuring it to the 'ConsoleListInterface.defaultPrintFunc' function. 

            helpPage (str): new user instructions for all application commands.

            topTextColor (str | (int, int, int)): the color for the text displayed above the list.
                                                  If string, must be compatible with termcolor.colored.
                                                  If int tuple, it will be the RGB values.
            
            itemColor (str | (int, int, int)): the color for the list items.
                                               If string, must be compatible with termcolor.colored.
                                               If int tuple, it will be the RGB values.

            pointerColor (str | (int, int, int)): the color for the '->' pointer.
                                                  If string, must be compatible with termcolor.colored.
                                                  If int tuple, it will be the RGB values.

            edgeColor (str): color of the edge around the console interface. To remove the edges, edgeColor must be an empty string ("").
                             If string, must be compatible with termcolor.colored.
                             If int tuple, it will be the RGB values.

            bgColor (str | (int, int, int)): the color for the background.
                                             If string, must be compatible with termcolor.colored highlight (on_{color}).
                                             If int tuple, it will be the RGB values.
                                             Note: the ConsoleListInterface will only apply bgColor to what it prints, not the entire console.

            helpSearchColor (str | (int, int, int)): the color for the help-page and search messages (the default is the standard console light grey).
                                                     If string, must be compatible with termcolor.colored.
                                                     If int tuple, it will be the RGB values.

            clearOnPrintList (bool): set False to avoid clearing the screen when printing the list of items.

            dontPrintList (bool): set True to stop the list from being printed when the visible interface is changed.

            supressColorWarning (bool): set this to True if the 'grey' color option prints visibly in the terminal, 
                                        in order to supress the warning for it.

        """
        # check for 'limits'
        if limits is not None: 
            # adding all existing limits to the new limits for the dimension checks 
            for limit in self._limits:
                if limit not in limits:
                    limits[limit] = self._limits[limit]

            # difference between RIGHT and LEFT must be at least _SPACESBEFORE + _MINNAMEWIDTH
            if self.LEFT in limits and self.RIGHT in limits and not (self._SPACESBEFORE + self._MINNAMEWIDTH <= limits[self.RIGHT] - limits[self.LEFT]):
                raise Exception(f"Width of interface must be at least {self._SPACESBEFORE + self._MINNAMEWIDTH}.")

            # difference between BOTTOM and TOP must be at least 3 (one item + "Type '?' for help page." message)
            if self.TOP in limits and self.BOTTOM in limits and not (3 <= limits[self.BOTTOM] - limits[self.TOP]):
                raise Exception(f"Height of interface must be at least 3.")

            if self.LEFT not in limits:
                limits[self.LEFT] = 1
            if self.TOP not in limits:
                limits[self.TOP] = 1

        # check for 'printFunc'
        if printFunc is not None:
            # testing param no. for the printFunc function
            paramNo = len(signature(printFunc).parameters) 
            if not (1 <= paramNo and paramNo <= 3):
                raise Exception("Wrong number of parameters for the printFunc function.")

        # termcolor grey is actually just black
        if not supressColorWarning and "grey" in [topTextColor, itemColor, helpSearchColor, edgeColor]:
            cls()
            moveCursor(0, 0)
            print("ConsoleListInterface.__init__ warning: termcolor 'grey' may not be visible in the terminal.")
            print("Consider changing it to 'light_grey' - the standard color of text in terminal.")
            print("Otherwise, use 'supressColorWarning=True' to supress this warning.\n")
            print("Press enter to continue.\n")
            waitForEnter()

        # bgColor is on_{color}
        if bgColor and not bgColor.startswith("on_"):
            cls()
            moveCursor(0, 0)
            print("ConsoleListInterface.__init__ warning: bgColor parameter should be in the 'on_{color}' format.\n")
            print("Press enter to continue.\n")
            waitForEnter()

        if specialCommands is not None: 
            self._specialCommands = specialCommands

        if rebindCommands is not None:
            self._commandBind     = {command: (self._commandBind[command] if command not in rebindCommands else lowercaseKey(rebindCommands[command])) for command in self._commandBind}
            self._actualCommands  = self._commandBind.values() # all the values that internal commands are bound to

        self._limits    = limits if limits is not None else self._limits
        prevEdgeColor   = self._edgeColor
        self._edgeColor = edgeColor if edgeColor else None if edgeColor == "" else self._edgeColor

        # edges were added, add space for them
        if prevEdgeColor is None and self._edgeColor is not None:
            self._limits[self.TOP]  += 1
            self._limits[self.LEFT] += 1

        # edges were removed, remove extra space 
        if prevEdgeColor is not None and self._edgeColor is None:
            self._limits[self.TOP]  -= 1
            self._limits[self.LEFT] -= 1

        # saving position
        currPos = self._getPos()

        # updating internal parameters
        self._consoleRight   = (os.get_terminal_size()[0] if self.RIGHT not in self._limits else self._limits[self.RIGHT]) - (self._edgeColor is not None)   # adding space for edge
        self._consoleBottom  = (os.get_terminal_size()[1] if self.BOTTOM not in self._limits else self._limits[self.BOTTOM]) - (self._edgeColor is not None) # adding space for edge
        self._itemsPerColumn = max(self._consoleBottom - 2 - len(self._topText) + 1 - self._limits[self.TOP] + 1 - self._limits[self.TOP] + 1, 1) # help page message, then startPrintLine
        self._separateInteractionPos = max(int(self._consoleBottom / 2) - 4, 0)
        self._maxNameWidth = self._consoleRight // self._shownColumns - self._SPACESBEFORE - 1
        self._leftmostColumn = max(self._column - self._shownColumns + 1, 1)

        # returning to saved position
        self.updatePos(currPos)

        if shownColumns is not None:
            self._shownColumns = shownColumns
        
        if printFunc is not None:
            self._printFunc = printFunc

        if helpPage is not None:
            self._helpPage = helpPage.split("\n")

        if topTextColor is not None:
            self._topTextColor = topTextColor

        if itemColor is not None:
            self._itemColor = itemColor

        if pointerColor is not None:
            self._pointerColor = pointerColor

        if bgColor is not None:
            self._bgColor = bgColor

        if helpSearchColor is not None:
            self._helpSearchColor = helpSearchColor

        if clearOnPrintList is not None:
            self._clearOnPrintList = clearOnPrintList

        # if any of these properties have been reconfigured, the visible interface will have changed
        if any(param is not None for param in [limits, shownColumns, printFunc, topTextColor, itemColor, pointerColor, edgeColor, bgColor, helpSearchColor]) and not dontPrintList:
            self.printList()

    def disableHelpPage(self, disableHelp: Optional[bool] = None):
        """Change whether the "Type '?' for help page." message is shown and the help page is printed.

        Args:
            disableHelp (bool): if None, help disabling will be toggled to the opposite value (True -> False, False -> True).
                                Otherwise it will be changed to the bool value of disableHelp.
        
        """
        if disableHelp:
            self._disableHelp = disableHelp
        else:
            self._disableHelp = not self._disableHelp

        self.printList() # reprint list to hide/unhide the "Type '?' for help page." message 


    def exitInterface(self):
        """Clears screen, shows cursor, moving it to the beginning of the console."""
        cls()
        cursor.show()
        moveCursor(0, 0)