"""Add training constructions while retaining G exactly; never runtime matching."""
import copy
import binding_curriculum as binding
import retained_coverage as retained

VERSION='public-additive-binding.v1'


def inventory():
    b=binding.inventory();g=retained.inventory()
    return {'version':VERSION,'grammar':{'retained':g['grammar'],'binding':b['grammar']},'families':{**g['families'],**b['families']},
            'mixture':'Keep every G row verbatim in order; append quarter-per-mode binding rows, preserving packet and golds with namespaced row IDs.',
            'case':'Literal binding vocabulary and parameter order from authored binding curriculum.',
            'meaning':'Existing complete G and binding semantics; class proportions preserved; development unchanged.'}


def transformed(originals):
    result=retained.transformed(originals)
    for row in binding.transformed(originals):
        if not row['constructionFamily'].startswith('binding-'):continue
        new=copy.deepcopy(row);new['id']='binding-addition:'+row['id'];result.append(new)
    return result
