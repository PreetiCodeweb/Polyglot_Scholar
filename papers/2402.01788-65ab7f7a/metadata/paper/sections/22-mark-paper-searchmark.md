#### <mark># PAPER SEARCH</mark> 

<mark>def get_paper_data(paper_url: str , fields: str ): """ Retrieves data of one paper based on URL """ rsp = requests.get(f"https :// api. semanticscholar.org/graph/v1/paper/ URL:{ paper_url}" , headers ={ "X-API -KEY": S2_API_KEY}, params ={ "fields": fields }) results = rsp.json() return rewsults</mark>
