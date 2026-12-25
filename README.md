# Console List Interface

## Description
The library for a Python interface which allows you to interact with a list of items in the console/terminal.

## Requirements (installed on setup)
- The [python-readchar](https://pypi.org/project/readchar/) library for reading keystrokes;
- The [cursor](https://pypi.org/project/cursor/) library for hiding the cursor in console;
- The [termcolor](https://pypi.org/project/termcolor/) library for printing colored names;
- (Optional) The [PyYAML](https://pypi.org/project/PyYAML/) library for loading menu structures - this library is not installed on setup, and the Python [JSON](https://docs.python.org/3/library/json.html) standard library can be used instead for loading menus models.

## Setup 
Simply run ```pip install .``` in the root directory, and pip will install this library as an importable Python package. <br>
The package name is ```ConsoleListInterface```. <br>
Import with ```from ConsoleListInterface import [ConsoleListInterface | MenuInterface | functionName]``` (the function can be any from the "Additional Functions" section). <br>
Uninstall with ```pip uninstall ConsoleListInterface```.

## Menu Interface
As a much more specific use-case and extension of the ConsoleListInterface, the MenuInterface class implements a simple interface for a menu tree. <br>
As is shown in this [example](examples/Menu%20Interface), the menu can be easily structured in the [YAML](https://yaml.org/) or [JSON](https://www.json.org/json-en.html) formats. <br>
The 'Main Menu' (its name can be changed through the primary key) and its subsequent submenus can have a combination of options and submenus - a submenu is a list item which leads to another menu, and an option is a the end of an option path (a leaf in the menu tree). <br>
The example includes possible implementations for single-select options, multi-select options, and controlling the level of an option. <br>
Note: to simplify the implementation, the options are string-key dictionary entries with a None or an empty string value (instead of simply being a string, since mixing strings with dicts that way would get quite stuffy and confusing).  

## Additional Functions
- ```autocomplete``` -> function for console input with autocomplete feature;
- ```moveCursor``` -> places the console cursor at given position (implementation might not work in all console environments);
- ```cls``` -> clears the screen;
- ```setTitle``` -> sets the title of the console window (might not work);
- ```lowercaseKey``` -> transforms key to lowercase for case-insensitive searches, without changing multi-character keys (like the arrow keys);
- ```readThreadFunc``` -> function for running a non-blocking reading thread;
- ```stripANSIfromText``` -> removes all ANSI control code sequences from text;
- ```splitText``` -> splits text with ANSI control code sequences into shorter lines;
- ```waitForEnter``` -> function for waiting specifically for enter to be pressed (also using readchar).

## Example Usages
### Simple Examples
- [Autocomplete](examples/Autocomplete) is how the function for console input with the autocomplete feature can be used;
- [Simple Console Interface](examples/Simple%20Console%20Interface) is the simplest version of using the ConsoleListInterface class;
- [Random Selector](examples/Random%20Selector) is how the class can be used for a simple visual random selector; 
- [Menu Interface](examples/Menu%20Interface) is how the MenuInterface class can be used for a simple menu implementation.

### More Complex Examples
This list is of somewhat complex projects that utilise the Console List Interface and Menu Interface:
- [Link Master](https://github.com/MihneaZar/link-master) -> console application for saving lists of links;
- [Dir-Explorer](https://github.com/MihneaZar/dir-explorer) -> console interface for moving between directories in Windows;
- [Get-Dicts](https://github.com/MihneaZar/get-dicts) -> console application for quickly accessing different groups of online dictionaries;
- [Youtube Player](https://github.com/MihneaZar/yt-playlists) -> console application for playing random videos from one or more Youtube playlists.

## Additional Information
Class functions are explained in the comments. <br>
Only tested on Windows 11.

-------------------------------------------------------------------------

*Copyright (c) 2026 Mihnea Bogdan Zarojanu*
