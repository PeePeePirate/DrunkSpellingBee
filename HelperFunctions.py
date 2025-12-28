import os

#   Function:       get_lines_of_file
#   Last Modified:  January 5, 2023
#   Purpose:        Gets and returns the number of lines in a file
#   In parameters:  file: Name of the input file
#   Return Value:   lines: number of lines in file

def get_lines_of_file(filename):
    count = 0
    ins = open(str(filename), "r")
    contents = ins.readlines()

    for line in contents:
        count += 1
    ins.close()
    return count

#   Function:       readIn
#   Last Modified:  February 25th
#   Purpose:        reads input files data o array of objects
#   In Parameters:  elves[]: Array of objects for the elves
#                   file: name of input file
#   Return Value:   Array


def read_in_lines(file, sep = "", strip = False):
    ins = open(str(file), "r")
    contents = ins.readlines()
    list = []

    for line in contents:
        if strip:
            line = line.strip()
        if sep:
            line = line.split(sep)                
        list.append(line)
    ins.close()
    return list

    #   Function:       output
#   Last Modified:  February 27th
#   Purpose:        outputs the individual elf data in a neat
#                   and well ordered columns. Prompts user and asks
#                   if they would like additional information to be pred
#   In-Parameters:  elves[]: Array  of objects for the elves
#                   lines: number of lines in input file
#                   sumBerry = the sum of fish caught
#                   sumFish = the sum of fish caught
#                   sumVeggie = the sum of veggies harvested
#                   sumCookie = the sum of cookies baked
#                   nameElves[] = array of names of elves who earned a rating of five
#                   isTypeElves[] = array of isTypes of elves who earned a rating of five
#                   i = number of elves who recieved a rating of five
#   Return Value:   None


def output_list(file, output_list, pretty = False, read_mode = 'w', start_fresh = True):
    if start_fresh:
        if os.path.exists(file):
            os.remove(file)
    out = open(file, str(read_mode), encoding="utf-8")
    if pretty is True:
        out.write(
            "----------------------------------------------------------------------\n")
    for line in output_list:
        out.write(str(line) + '\n')
        
    if pretty is True:
        out.write(
            "----------------------------------------------------------------------\n")
        out.write("\n\n\n\n")

#   Function:       output
#   Last Modified:  February 27th
#   Purpose:        outputs the individual elf data in a neat
#                   and well ordered columns. Prompts user and asks
#                   if they would like additional information to be pred
#   In-Parameters:  elves[]: Array  of objects for the elves
#                   lines: number of lines in input file
#                   sumBerry = the sum of fish caught
#                   sumFish = the sum of fish caught
#                   sumVeggie = the sum of veggies harvested
#                   sumCookie = the sum of cookies baked
#                   nameElves[] = array of names of elves who earned a rating of five
#                   isTypeElves[] = array of isTypes of elves who earned a rating of five
#                   i = number of elves who recieved a rating of five
#   Return Value:   None


def output_string(file, output_string, pretty = False, read_mode = 'w', start_fresh = True):
    if start_fresh:
        if os.path.exists(file):
            os.remove(file)
    
    out = open(file, str(read_mode))
    
    if pretty is True:
        out.write(
            "----------------------------------------------------------------------\n")
    
    out.write(str(output_string) + '\n')
        
    if pretty is True:
        out.write(
            "----------------------------------------------------------------------\n")
        out.write("\n\n\n\n")