import { test, expect } from '@playwright/test'

/**
 * E2E tests for location management flow
 * Story 3.3: Multi-Location Management (Progressive Enhancement)
 *
 * Tests cover:
 * - AC#1: Location list view with primary badge
 * - AC#2: Add location form with address/website validation
 * - AC#3: Location creation
 * - AC#4: Edit location
 * - AC#5: Delete location (multiple locations)
 * - AC#6: Delete prevention (last location)
 * - AC#7: Set as primary location
 */

const BASE_URL = 'http://localhost:5173'
const API_URL = 'http://localhost:8000/api/v1'

// Test user credentials (must be verified user with company)
const TEST_USER = {
  email: 'khujta@gmail.com',
  password: 'password.123',
}

test.describe('Location Management Flow', () => {
  let authToken: string
  let companyId: number

  test.beforeAll(async ({ request }) => {
    // Login to get auth token
    const loginResponse = await request.post(`${API_URL}/login/access-token`, {
      form: {
        username: TEST_USER.email,
        password: TEST_USER.password,
      },
    })

    if (loginResponse.ok()) {
      const data = await loginResponse.json()
      authToken = data.access_token
    }
  })

  test.beforeEach(async ({ page }) => {
    // Skip if no auth token (user doesn't exist or invalid)
    test.skip(!authToken, 'Requires valid test user with company')

    // Set auth in localStorage before navigating
    await page.goto(BASE_URL)
    await page.evaluate((token) => {
      localStorage.setItem('access_token', token)
    }, authToken)
  })

  test('AC#1: displays location list with primary badge', async ({ request }) => {
    test.skip(!authToken, 'Requires valid test user')

    // Get company info first
    const companyResponse = await request.get(`${API_URL}/companies/me`, {
      headers: { Authorization: `Bearer ${authToken}` },
    })

    if (!companyResponse.ok()) {
      test.skip(true, 'User has no company')
      return
    }

    const company = await companyResponse.json()
    companyId = company.id

    // Get locations via API
    const locationsResponse = await request.get(
      `${API_URL}/companies/${companyId}/locations`,
      { headers: { Authorization: `Bearer ${authToken}` } }
    )

    expect(locationsResponse.ok()).toBeTruthy()
    const locationsData = await locationsResponse.json()

    // Verify we have at least one location
    expect(locationsData.data.length).toBeGreaterThan(0)

    // Verify primary location exists
    const primaryLocation = locationsData.data.find((loc: { is_primary: boolean }) => loc.is_primary)
    expect(primaryLocation).toBeDefined()
  })

  test('AC#2, AC#3: create location with address', async ({ request }) => {
    test.skip(!authToken, 'Requires valid test user')

    // Get company
    const companyResponse = await request.get(`${API_URL}/companies/me`, {
      headers: { Authorization: `Bearer ${authToken}` },
    })

    if (!companyResponse.ok()) {
      test.skip(true, 'User has no company')
      return
    }

    const company = await companyResponse.json()

    // Create location with address
    const timestamp = Date.now()
    const createResponse = await request.post(
      `${API_URL}/companies/${company.id}/locations`,
      {
        headers: { Authorization: `Bearer ${authToken}` },
        data: {
          name: `Test Location ${timestamp}`,
          address: 'Av. Test 123, Santiago',
        },
      }
    )

    expect(createResponse.ok()).toBeTruthy()
    const created = await createResponse.json()

    expect(created.status).toBe('success')
    expect(created.data.name).toBe(`Test Location ${timestamp}`)
    expect(created.data.address).toBe('Av. Test 123, Santiago')
    expect(created.data.is_primary).toBe(false) // Second+ location is not primary

    // Clean up: delete the created location
    await request.delete(`${API_URL}/locations/${created.data.id}`, {
      headers: { Authorization: `Bearer ${authToken}` },
    })
  })

  test('AC#2: validation requires address OR website', async ({ request }) => {
    test.skip(!authToken, 'Requires valid test user')

    const companyResponse = await request.get(`${API_URL}/companies/me`, {
      headers: { Authorization: `Bearer ${authToken}` },
    })

    if (!companyResponse.ok()) {
      test.skip(true, 'User has no company')
      return
    }

    const company = await companyResponse.json()

    // Try to create location without address or website
    const createResponse = await request.post(
      `${API_URL}/companies/${company.id}/locations`,
      {
        headers: { Authorization: `Bearer ${authToken}` },
        data: {
          name: 'Invalid Location',
          // No address or website
        },
      }
    )

    // Should fail with 422 validation error
    expect(createResponse.status()).toBe(422)
  })

  test('AC#4: update location', async ({ request }) => {
    test.skip(!authToken, 'Requires valid test user')

    const companyResponse = await request.get(`${API_URL}/companies/me`, {
      headers: { Authorization: `Bearer ${authToken}` },
    })

    if (!companyResponse.ok()) {
      test.skip(true, 'User has no company')
      return
    }

    const company = await companyResponse.json()

    // Create a test location
    const timestamp = Date.now()
    const createResponse = await request.post(
      `${API_URL}/companies/${company.id}/locations`,
      {
        headers: { Authorization: `Bearer ${authToken}` },
        data: {
          name: `Original Name ${timestamp}`,
          address: 'Original Address',
        },
      }
    )

    const created = await createResponse.json()
    const locationId = created.data.id

    // Update the location
    const updateResponse = await request.put(
      `${API_URL}/locations/${locationId}`,
      {
        headers: { Authorization: `Bearer ${authToken}` },
        data: {
          name: `Updated Name ${timestamp}`,
          address: 'Updated Address',
        },
      }
    )

    expect(updateResponse.ok()).toBeTruthy()
    const updated = await updateResponse.json()

    expect(updated.data.name).toBe(`Updated Name ${timestamp}`)
    expect(updated.data.address).toBe('Updated Address')

    // Clean up
    await request.delete(`${API_URL}/locations/${locationId}`, {
      headers: { Authorization: `Bearer ${authToken}` },
    })
  })

  test('AC#5: delete location when multiple exist', async ({ request }) => {
    test.skip(!authToken, 'Requires valid test user')

    const companyResponse = await request.get(`${API_URL}/companies/me`, {
      headers: { Authorization: `Bearer ${authToken}` },
    })

    if (!companyResponse.ok()) {
      test.skip(true, 'User has no company')
      return
    }

    const company = await companyResponse.json()

    // Create a test location to delete
    const timestamp = Date.now()
    const createResponse = await request.post(
      `${API_URL}/companies/${company.id}/locations`,
      {
        headers: { Authorization: `Bearer ${authToken}` },
        data: {
          name: `To Delete ${timestamp}`,
          address: 'Delete Me Address',
        },
      }
    )

    const created = await createResponse.json()
    const locationId = created.data.id

    // Delete the location
    const deleteResponse = await request.delete(
      `${API_URL}/locations/${locationId}`,
      { headers: { Authorization: `Bearer ${authToken}` } }
    )

    expect(deleteResponse.status()).toBe(204)

    // Verify it's deleted (should return 404)
    const getResponse = await request.get(`${API_URL}/locations/${locationId}`, {
      headers: { Authorization: `Bearer ${authToken}` },
    })

    expect(getResponse.status()).toBe(404)
  })

  test('AC#6: cannot delete last location', async ({ request }) => {
    test.skip(!authToken, 'Requires valid test user')

    const companyResponse = await request.get(`${API_URL}/companies/me`, {
      headers: { Authorization: `Bearer ${authToken}` },
    })

    if (!companyResponse.ok()) {
      test.skip(true, 'User has no company')
      return
    }

    const company = await companyResponse.json()

    // Get current locations
    const locationsResponse = await request.get(
      `${API_URL}/companies/${company.id}/locations`,
      { headers: { Authorization: `Bearer ${authToken}` } }
    )

    const locations = await locationsResponse.json()

    // If only 1 location, try to delete it
    if (locations.data.length === 1) {
      const deleteResponse = await request.delete(
        `${API_URL}/locations/${locations.data[0].id}`,
        { headers: { Authorization: `Bearer ${authToken}` } }
      )

      // Should fail with 400
      expect(deleteResponse.status()).toBe(400)

      const errorData = await deleteResponse.json()
      expect(errorData.detail).toContain('última ubicación')
    } else {
      // Create a scenario where we have only 1 location
      // For this test, we'll just verify the API rejects deletion when count = 1
      test.skip(true, 'User has multiple locations - cannot test last location deletion')
    }
  })

  test('AC#7: set location as primary', async ({ request }) => {
    test.skip(!authToken, 'Requires valid test user')

    const companyResponse = await request.get(`${API_URL}/companies/me`, {
      headers: { Authorization: `Bearer ${authToken}` },
    })

    if (!companyResponse.ok()) {
      test.skip(true, 'User has no company')
      return
    }

    const company = await companyResponse.json()

    // Create a second location
    const timestamp = Date.now()
    const createResponse = await request.post(
      `${API_URL}/companies/${company.id}/locations`,
      {
        headers: { Authorization: `Bearer ${authToken}` },
        data: {
          name: `New Primary ${timestamp}`,
          address: 'New Primary Address',
        },
      }
    )

    const created = await createResponse.json()
    const newLocationId = created.data.id

    // Set as primary
    const setPrimaryResponse = await request.post(
      `${API_URL}/locations/${newLocationId}/set-primary`,
      { headers: { Authorization: `Bearer ${authToken}` } }
    )

    expect(setPrimaryResponse.ok()).toBeTruthy()
    const setPrimaryResult = await setPrimaryResponse.json()

    expect(setPrimaryResult.data.is_primary).toBe(true)
    expect(setPrimaryResult.message).toBe('Ubicación principal actualizada')

    // Verify only one primary location
    const locationsResponse = await request.get(
      `${API_URL}/companies/${company.id}/locations`,
      { headers: { Authorization: `Bearer ${authToken}` } }
    )

    const allLocations = await locationsResponse.json()
    const primaryLocations = allLocations.data.filter((loc: { is_primary: boolean }) => loc.is_primary)

    expect(primaryLocations.length).toBe(1)
    expect(primaryLocations[0].id).toBe(newLocationId)

    // Clean up: set original back as primary and delete new one
    const originalPrimary = allLocations.data.find(
      (loc: { id: number; is_primary: boolean }) => !loc.is_primary && loc.id !== newLocationId
    )

    if (originalPrimary) {
      await request.post(`${API_URL}/locations/${originalPrimary.id}/set-primary`, {
        headers: { Authorization: `Bearer ${authToken}` },
      })
    }

    await request.delete(`${API_URL}/locations/${newLocationId}`, {
      headers: { Authorization: `Bearer ${authToken}` },
    })
  })
})
