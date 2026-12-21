# INSERT DATA - Insert additional data into named graph

PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

INSERT DATA {
    GRAPH <http://example.org/g1> {
        wd:Q30 rdfs:label "United States"@en ;
               wdt:P31 wd:Q6256 .
        wd:Q145 rdfs:label "United Kingdom"@en ;
                wdt:P31 wd:Q6256 .
    }
}
