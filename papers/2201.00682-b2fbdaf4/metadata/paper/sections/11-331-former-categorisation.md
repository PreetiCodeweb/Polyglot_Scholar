#### **3.3.1 Former categorisation** 

The already mentioned three most recent [9,58,92] and one older but highly influential [16] literature reviews in scientific paper recommendation utilise different categorisations to group approaches. Beel et al. [16] categorise observed papers by their underlying recommendation principle into stereotyping, content-based filtering, collaborative filtering, co-occurrence, graph-based, global relevance and hybrid models. Bai et al. [9] only utilise the classes contentbased filtering, collaborative filtering, graph-based methods, hybridmethodsandothermodels.LiandZou[58]usethecategories content-based recommendation, hybrid recommendation, graph-based recommendation and recommendation based on deep learning. Shahid et al. [92] label approaches 

> 8 These papers could either be a demo paper and a later published full paper or the conference and journal version of the same approach, which is then slightly extended by more experiments. These paper clusters are no exact duplicates or fraudulent publications. 

by the criterion they identify relevant papers with: content, metadata, collaborative filtering and citations. 

The four predominant categories thus are content-based filtering, collaborative filtering, graph-based and hybrid systems. Most of these categories are defined precisely but graph-based approaches are not always characterised concisely: _Content-based filtering_ (CBF) methods are said to be ones where user interest is inferred by observing their historic interactions with papers [9,16,58]. Recommendations are composed by observing features of papers and users [5]. In _collaborative filtering_ (CF) systems the preferences of users similar to a current one are observed to identify likely relevant publications [9,16,58]. Current users’ past interactions need to be similar to similar users’ past interactions [9,16]. _Hybrid_ approaches are ones which combine multiple types of recommendations [9,16,58]. 

_Graph-based_ methods can be characterised in multiple ways. A very narrow definition only encompasses ones which observe the recommendation task as a link prediction problem or utilise random walk [5]. Another less strict definition identifies these systems as ones which construct networks of papers and authors and then apply some graph algorithm to estimate relevance [9]. Another definition specifies this class as one using graph metrics such as random walk with restart, bibliographic coupling or co-citation inverse document frequency [106]. Li and Zhou [58] abstain from clearly characterising this type of systems directly but give examples which hint that in their understanding of graphbased methods somewhere in the recommendation process, some type of graph information, e.g. bibliographic coupling or co-citation strength, should be used. Beel et al. [16] as well as Bai et al. [9] follow a similar line, they characterise graphbased methods broadly as ones which build upon the existing connections in a scientific context to construct a graph network. 

When trying to classify approaches by their recommendation type, we encountered some problems: 

1. We have to refrain from only utilising the labels the works give themselves (see Table 2 for an overview of selflabels of works which do classify themselves). Works do not necessarily (clearly) state, which category they belong to [28,49,60]. Another problem with self-labelling is authors’ individual definitions of categories while disregarding all possible ones (as e.g. seen with Afsar et al. [1] or Ali et al. [5]). Mis-definition or omitting of categories could lead to an incorrect classification. 

2. When considering the broadest definition of graph-based methods many recent paper recommendation systems tend to belong to the class of hybrid methods. Most of the approaches [5,46,48,49,57,88,105,117] utilise some type of graph structure information as part of the approach which would classify them as graph-based but as they 

123 

Scientific paper recommendation systems: a literature review of recent publications 

339 

**Table 2** Indications as what type of paper recommendation system works describe themselves with indication if the description is a common used label (c) 

|Work|Label|c|
|---|---|---|
|[1]|Knowledge-based|×|
|[3]|Hybrid|✓|
|[4]|Deep learning-based|✓|
|[5]|Unified model|×|
|[19]|Graph-based|✓|
|[21]|User-specific|×|
|[24]|Hybrid|✓|
|[29]|Graph-based|✓|
|[30]|Active one-shot learning|×|
|[37]|Collaborative filtering|✓|
|[39]|Hybrid|✓|
|[41]|Hybrid|✓|
|[44]|Hybrid|✓|
|[45]|Hybrid|✓|
|[46]|hybrid|✓|
|[55]|Hybrid|✓|
|[57]|Network-based|×|
|[59]|Content-based|✓|
|[61]|Graph-based|✓|
|[62]|Neuro-collaborative filtering|×|
|[63]|Meta-path based|×|
|[64]|Heterogeneous graph representation based|×|
|[65]|Social network-based|×|
|[69]|Hybrid|✓|
|[71]|Content-based|✓|
|[74–76]|Content-based|✓|
|[84]|Hybrid|✓|
|[86]|Content-based|✓|
|[89]|Collaborative filtering|✓|
|[88]|Hybrid|✓|
|[93,94]|In-text citation frequencies-based|×|
|[96]|Hybrid|✓|
|[98]|content-based|✓|
|[104]|Hybrid|✓|
|[106]|Graph-based|✓|
|[108]|Hybrid|✓|
|[113]|Knowledge-aware path recurrent network|×|
|[109]|Graph-based|✓|
|[110]|Hybrid|✓|
|[111]|Hybrid|✓|
|[117]|Hybrid|✓|
|[118]|Network|×|
|[123]|Hybrid|✓|



also utilise historic user-interaction data or descriptions of paper features (see, e.g. Li et al. [57] who describe their approach as network-based while using a graph structure, textual components and user profiles) which would render them as either CF or CBF also. 

Thus we argue the former categories do not suffice to classify the particularities of current approaches in a meaningful way. So instead, we introduce more dimensions by which systems could be grouped.
