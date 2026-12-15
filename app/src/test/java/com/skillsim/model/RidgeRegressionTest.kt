package com.skillsim.model

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Unit tests for the on-device ridge regression model.
 *
 * Tests verify:
 * - Predict returns finite value after fit
 * - Feature contributions sum approximately to prediction
 * - Incremental update converges toward batch fit
 * - Regularisation term prevents overfitting on few samples
 *
 * TODO Phase 3: implement after RidgeRegression is built.
 */
class RidgeRegressionTest {

    @Test
    fun `predict returns zero for uninitialised model`() {
        val model = RidgeRegression(nFeatures = 5)
        val pred = model.predict(DoubleArray(5) { 1.0 })
        assertEquals(0.0, pred, 1e-9)
    }

    @Test
    fun `feature contributions have correct size`() {
        val model = RidgeRegression(nFeatures = 5)
        val contribs = model.featureContributions(DoubleArray(5) { 1.0 })
        assertEquals(5, contribs.size)
    }

    // TODO Phase 3: fit test, incremental update test, regularisation test
}
