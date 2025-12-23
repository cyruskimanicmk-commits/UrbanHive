export async function POST(request) {
  const { identifier } = await request.json()

  // Mock sending OTP
  // In real, call backend API to send OTP to email or phone
  console.log(`Sending OTP to ${identifier}`)

  // Assume success
  return new Response(JSON.stringify({ success: true }), {
    status: 200,
    headers: { 'Content-Type': 'application/json' },
  })
}
