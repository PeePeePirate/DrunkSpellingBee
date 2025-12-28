import requests
import subprocess
from HelperFunctions import read_in_lines, output_string, output_list

input_file_name = 'dictionary_words.txt'

output_file_name = 'defined_words.txt'

def main():
# Read in newline seperated file
    spelling_bee_list = read_in_lines(input_file_name, '',True)
    print(spelling_bee_list)
    list_of_defined_words = []
    definition = []
    sentence = []
    part_of_speech = []
    audio = []
    for word in spelling_bee_list:
        list_of_defined_words.append(get_definition(word))
    for defined in list_of_defined_words:
        part_of_speech.append(defined['part_of_speech'])
        definition.append(defined['definition'])
        sentence.append(defined['sentence'])
        audio.append(defined['audio'])
    
    
    output_list(output_file_name, part_of_speech, False, 'w')
    output_string(output_file_name, '\n', False, 'a', False)    
    output_list(output_file_name, definition, False, 'a', False)
    output_string(output_file_name, '\n', False, 'a', False)
    output_list(output_file_name, sentence, False, 'a', False)
    output_string(output_file_name, '\n', False, 'a', False)
    output_list(output_file_name, audio, False, 'a', False)

    subprocess.call(('open', output_file_name))

    return 0

# loop through each word in file and call dictionary API on it
def get_definition(lookup_word):
    url = 'https://api.dictionaryapi.dev/api/v2/entries/en/'
    response = (requests.get(url + lookup_word)).json()
    defined_word = {}
    na = 'N/A'
    print('looking up definition for: ' + lookup_word)
    for thing in response:
        if 'meanings' in thing:
            meanings = thing['meanings']
            # Grab Definition w/ example
            for meaning in meanings:
                definitions = meaning['definitions']
                for possible_definition in definitions:
                    if 'example' in possible_definition:
                        #put definition and example in variables
                        definition = possible_definition['definition']
                        sentence = possible_definition['example']
                        part_of_speech = meaning['partOfSpeech']
                    elif 'definition' in possible_definition:
                        #put definition and example in variables
                        definition = possible_definition['definition']
                        part_of_speech = meaning['partOfSpeech']
        else:
            definition = 'COULD NOT FIND DEFINITION'
            part_of_speech = 'COULD NOT FIND PART OF SPEECH'



    if 'sentence' not in locals():
        print('Error, no example sentence for the word: ' + lookup_word)

    if 'part_of_speech' not in locals():
        print('Error, no part_of_speech for the word: ' + lookup_word)

    if 'definition' not in locals():
        print('Error, no definition for the word: ' + lookup_word)

    # Grab phoentics
    if definition != 'COULD NOT FIND DEFINITION' and response[0]['phonetics']: 
        audio = response[0]['phonetics'][0]['audio'] if response[0]['phonetics'][0]['audio'] else na 
    else:
        print('Error: No Audio file for the word: ' + lookup_word)

    if 'part_of_speech' in locals():
        defined_word['part_of_speech'] = part_of_speech
    else:
        defined_word['part_of_speech'] = na
    
    if 'definition' in locals():
        defined_word['definition'] = definition
    else:
        defined_word['definition'] = na
    
    if 'sentence' in locals():
        defined_word['sentence'] = sentence
    else:
        defined_word['sentence'] = na
    
    if 'audio' in locals():
        defined_word['audio'] = audio
    else:
        defined_word['audio'] = na

    print('\n#############################\n')

    return defined_word


main()