"""Stateless source-bound training rates; no inference decisions or eager ML."""
import math
import types

PROFILE='literal-cosine-training.v1'


def declaration():
    return {'id':'global-step-cosine.v1','firstStep':1,'totalSteps':6000,
            'peakRate':.0001,'minimumRate':.00001}


def validate(spec):
    if (not isinstance(spec,dict) or spec!=declaration()
            or any(type(spec.get(k)) is not int for k in ['firstStep','totalSteps'])
            or any(type(spec.get(k)) is not float for k in ['peakRate','minimumRate'])):
        raise ValueError('Exact source-bound global-step cosine schedule required')
    return spec


def rate(step,spec):
    spec=validate(spec)
    if type(step) is not int or not spec['firstStep']<=step<=spec['totalSteps']:
        raise ValueError('Committed global optimizer step within declared schedule required')
    progress=(step-spec['firstStep'])/(spec['totalSteps']-spec['firstStep'])
    return spec['minimumRate']+(spec['peakRate']-spec['minimumRate'])*(1+math.cos(math.pi*progress))/2


def training_view(f,spec):
    validate(spec);schedule=declaration();original=f.training;nominal=dict(original.OPTIMIZER)
    def step(parameters,gradients,moments,global_step,cfg,*args,**kwargs):
        if (not isinstance(cfg,dict) or cfg!=nominal
                or any(type(v) not in (int,float) or not math.isfinite(v) for v in cfg.values())
                or cfg.get('learningRate')!=schedule['peakRate']):
            raise ValueError('Unchanged original nominal optimizer required')
        effective=rate(global_step,schedule)
        updated,state,clipping=original.adamw_step(parameters,gradients,moments,global_step,
                                                  {**cfg,'learningRate':effective},*args,**kwargs)
        return updated,state,{**clipping,'effectiveLearningRate':effective}
    training=types.SimpleNamespace(**{**vars(original),'adamw_step':step})
    return types.SimpleNamespace(**{**vars(f),'training':training})
