import numpy as np
import pytest

from lipucb.algorithms.cover_zooming import CoverZooming, uncovered_point


def test_interval_boundary_does_not_remove_either_side():
    point = uncovered_point(np.array([[.25], [.75]]), np.array([.1, .1]), [(0., 1.)])
    assert point is not None
    assert np.all(np.abs(point[0] - np.array([.25, .75])) > .1)
    assert uncovered_point(np.array([[.25], [.75]]), np.array([.25, .25]), [(0., 1.)]) is None


def test_two_dimensional_interior_hole():
    centers = np.array([[0., 0.], [0., 1.], [1., 0.], [1., 1.]])
    point = uncovered_point(centers, np.full(4, .7), [(0., 1.), (0., 1.)])
    assert np.allclose(point, [.5, .5])
    assert uncovered_point(centers, np.full(4, .72), [(0., 1.), (0., 1.)]) is None


def test_oracle_against_dense_witnesses():
    rng = np.random.default_rng(73)
    grid = np.stack(np.meshgrid(np.linspace(0, 1, 71), np.linspace(0, 1, 71)), -1).reshape(-1, 2)
    for n in (1, 2, 3, 4, 9, 20):
        for _ in range(20):
            centers = rng.random((n, 2))
            radii = rng.uniform(.05, .7, n)
            point = uncovered_point(centers, radii, [(0., 1.), (0., 1.)])
            dense_uncovered = np.any(np.all(np.linalg.norm(grid[:, None] - centers, axis=2) > radii, axis=1))
            if point is None:
                assert not dense_uncovered
            else:
                assert np.all(np.linalg.norm(point - centers, axis=1) > radii - 1e-14)


@pytest.mark.parametrize('dim', [1, 2])
def test_phase_reset_and_coverage_after_activation(dim):
    algorithm = CoverZooming(((0., 1.),) * dim, np.random.default_rng(0), 2., .1)
    for t in range(1, 127):
        point = algorithm.pull(t)
        radii = algorithm.radii()
        assert np.any(radii >= 1) or uncovered_point(algorithm.centers, radii / 2, algorithm.bounds) is None
        if t in (1, 3, 7, 15, 31, 63):
            assert len(algorithm.counts) == 1
            assert algorithm.counts.sum() == 0
        algorithm.receive_reward(t, .5)


def test_bernoulli_radius_is_original():
    algorithm = CoverZooming(((0., 1.),), np.random.default_rng(0), 1., .5)
    algorithm.counts = np.arange(10)
    assert np.allclose(algorithm.radii(), np.sqrt(8 / (2 + algorithm.counts)))


def test_oracle_matches_exhaustive_power_vertices():
    from itertools import combinations
    rng = np.random.default_rng(812)
    for n in (3, 4, 8, 15):
        for _ in range(12):
            centers = rng.random((n, 2))
            radii = rng.uniform(.15, .7, n)
            weights = (centers**2).sum(axis=1) - radii**2
            vertices = [[x,y] for x in (0.,1.) for y in (0.,1.)]
            for a,b in combinations(range(n),2):
                normal = 2*(centers[b]-centers[a])
                rhs = weights[b]-weights[a]
                for axis in (0,1):
                    if normal[axis] == 0:
                        continue
                    for edge in (0.,1.):
                        point = [edge,edge]
                        point[axis] = (rhs-normal[1-axis]*edge)/normal[axis]
                        if 0<=point[axis]<=1:
                            vertices.append(point)
            for a,b,c in combinations(range(n),3):
                matrix=2*np.array([centers[b]-centers[a],centers[c]-centers[a]])
                if np.linalg.det(matrix) == 0:
                    continue
                point=np.linalg.solve(matrix,weights[[b,c]]-weights[a])
                if np.all((point>=0)&(point<=1)):
                    vertices.append(point)
            vertices=np.array(vertices)
            max_power=np.max(np.min(((vertices[:,None]-centers)**2).sum(axis=2)-radii**2,axis=1))
            witness=uncovered_point(centers,radii,[(0.,1.),(0.,1.)])
            assert (witness is not None) == (max_power>0)


def test_registry_keeps_legacy_and_new_implementations_distinct():
    from lipucb.experiment.registry import make_algorithm, make_benchmark
    benchmark=make_benchmark('sine_peak08')
    for name,calibrated in [('zooming_cover_cal',True),('zooming_cover_stock',False)]:
        algorithm=make_algorithm(name,benchmark,np.random.default_rng(0),{'sigma':.15})
        assert isinstance(algorithm,CoverZooming)
        assert algorithm.calibrated is calibrated and algorithm.sigma==.15
    legacy=make_algorithm('zooming_cal',benchmark,np.random.default_rng(0),{'sigma':.15,'horizon':100})
    assert not isinstance(legacy,CoverZooming)


def test_new_arm_radius_covers_large_lipschitz_domain():
    algorithm=CoverZooming(((0.,1.),(0.,1.)),np.random.default_rng(0),100.,.1)
    algorithm.pull(1)
    assert algorithm.radii()[0]>1
    assert len(algorithm.centers)==1


@pytest.mark.parametrize('sigma',[0.,.05,.8,float('nan')])
def test_unsupported_noise_contract_is_rejected(sigma):
    with pytest.raises(ValueError):
        CoverZooming(((0.,1.),),np.random.default_rng(0),1.,sigma)
