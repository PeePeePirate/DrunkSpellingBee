import http.client
import ast

url = 'wordsapiv1.p.rapidapi.com'


headers = {
    'x-rapidapi-key': "12bc3f4bacmshc4ac9644a68b734p15ef70jsn73a31bd95d01",
    'x-rapidapi-host': "wordsapiv1.p.rapidapi.com"
}

class DictionaryWord:
	word: str
	definition: str
	part_of_speech: str
	synonyms: str
	example: str

def main():
	get_word()
	return


def get_word():
	conn = http.client.HTTPSConnection(url)

	conn.request("GET", "/words?random=true", headers=headers)

	res = conn.getresponse()
	data = res.read()

	word_info = ast.literal_eval(data.decode("utf-8"))

	print(word_info)



main()