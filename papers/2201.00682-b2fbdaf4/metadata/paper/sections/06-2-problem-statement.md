## **2 Problem statement** 

Over the years different formulations for a problem statement of a paper recommendation system have emerged. In general they should specify the input for the recommendation system, the type of recommendation results, the point in time when the recommendation will be made and which specific goal an approach tries to achieve. Additionally, the target audience should be specified. 

As _input_ we can either specify an initial paper [28], keywords [117], a user [37], a user and a paper [5] or more complex information such as user-constructed knowledge graphs [109]. Users can be modelled as a combination of features of papers they interacted with [19,21], e.g. their clicked [26] or authored publications [22]. Papers can for example be represented by their textual content [88]. 

_As types of recommendation_ we could either specify single (independent) papers [37] or a set of papers which is to be observed completely to satisfy the information need [61]. A study by Beierle et al. [18] found that existing digital libraries recommend between three and ten single papers, in their case the optimal number of suggestions to display to users was five to six. 

As for the _point in time_ , most work focuses on immediate recommendation of papers. Only a few approaches also consider delayed suggestion<sup>2</sup> via newsletter for example [56]. 

In general, recommended papers should be relevant in one way or another to achieve certain _goals_ . The intended goal of authors of papers could, e.g. either be to recommend papers which should be read [109] by a user or recommend papers which are simply somehow related to an initial paper [28], by topic, citations or user interactions. 

Different _target audiences_ , for example junior or senior researcher, have different demands from paper recommendation systems [9]. Usually paper recommendation approaches target single users but there are also works which strive to recommend papers for sets of users [110,111].
