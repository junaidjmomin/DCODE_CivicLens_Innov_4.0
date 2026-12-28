import { motion } from 'framer-motion'
import { TrendingUp, Shield, Clock, Eye } from 'lucide-react'

export function ImpactMetricsSection() {
  const capabilities = [
    { icon: TrendingUp, title: 'Issue Prioritization', description: 'Explore rule-based risk scoring and optional AI classification.' },
    { icon: Shield, title: 'Audit Trail', description: 'Prototype contracts and optional evidence references, not a fraud-prevention guarantee.' },
    { icon: Clock, title: 'Status Tracking', description: 'Follow reported, assigned, and resolved states. No response-time SLA is offered.' },
    { icon: Eye, title: 'Reviewable Records', description: 'Inspect the workflow in a local dashboard without claiming production impact.' },
  ]

  return (
    <section id="impact" className="py-24 bg-gradient-to-br from-gray-900 via-blue-900 to-purple-900 text-white">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <h2 className="text-4xl font-bold text-center mb-6">Prototype Capabilities</h2>
        <p className="text-xl text-blue-100 text-center max-w-3xl mx-auto mb-16">
          A hackathon exploration, not a deployed municipal service. Adoption, cost savings,
          and resolution improvements have not been independently measured.
        </p>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8">
          {capabilities.map(({ icon: Icon, title, description }, index) => (
            <motion.article key={title} className="glass rounded-2xl p-8 border border-white/10"
              initial={{ opacity: 0, y: 20 }} whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }} transition={{ delay: index * 0.1 }}>
              <Icon className="w-10 h-10 mb-6" />
              <h3 className="text-xl font-bold mb-3">{title}</h3>
              <p className="text-blue-100">{description}</p>
            </motion.article>
          ))}
        </div>
      </div>
    </section>
  )
}
