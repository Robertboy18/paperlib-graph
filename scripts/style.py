"""Colours and families shared by the map and the pages (dark surface; the validated dark categorical steps, in their
fixed order)."""
FAMILIES = [
    ('Analysis', '#338ced', ['Analysis', 'MeasureTheory', 'NumericalAnalysis', 'Optimization', 'Dynamics']),
    ('Probability and information', '#e76624', ['Probability', 'Statistics', 'InformationTheory']),
    ('Combinatorics and computation', '#00a888', ['Combinatorics', 'Computability']),
    ('Number theory', '#d28e05', ['NumberTheory']),
    ('Geometry and topology', '#e24d8b', ['Geometry', 'Topology', 'AlgebraicTopology', 'LowDimTopology', 'KnotTheory']),
    ('Algebra', '#0aac23', ['Algebra', 'AlgebraicGeometry', 'CategoryTheory', 'Condensed', 'FieldTheory',
                            'GroupTheory', 'LinearAlgebra', 'RepresentationTheory', 'RingTheory']),
    ('Logic and foundations', '#9887ef', ['Logic', 'ModelTheory', 'SetTheory', 'Order']),
]
OTHER = ('Infrastructure', '#9c9c9c')
SURFACE, TEXT1, TEXT2 = '#191919', '#efefef', '#9c9c9c'
_FAM = {f: (n, c) for n, c, fs in FAMILIES for f in fs}


def fam(field):
    return _FAM.get(field, OTHER)
