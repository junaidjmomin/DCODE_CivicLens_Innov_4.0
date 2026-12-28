import { Card, CardContent, CardHeader } from '@/components/ui/card'

export function ReviewsSection() {
  const roles = [
    { title: 'Field Surveyor', description: 'Capture a civic issue, location, and supporting evidence for review.' },
    { title: 'Ward Engineer', description: 'Review assigned work and submit resolution evidence through the prototype workflow.' },
    { title: 'Administrator', description: 'Inspect issue analytics and fund records in the dashboard.' },
  ]

  return (
    <section id="reviews" className="py-24 bg-gradient-to-br from-blue-50 via-white to-purple-50 dark:from-gray-900 dark:to-blue-900/20">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <h2 className="text-4xl font-bold text-center mb-6">Designed Around Civic Workflows</h2>
        <p className="text-xl text-muted-foreground text-center mb-16">
          Intended prototype roles, not customer testimonials or government endorsements.
        </p>
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {roles.map(role => (
            <Card key={role.title}>
              <CardHeader><h3 className="text-xl font-bold">{role.title}</h3></CardHeader>
              <CardContent><p className="text-muted-foreground">{role.description}</p></CardContent>
            </Card>
          ))}
        </div>
      </div>
    </section>
  )
}
