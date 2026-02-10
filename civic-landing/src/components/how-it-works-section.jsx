import { motion } from 'framer-motion'
import { Card, CardContent } from '@/components/ui/card'
import { 
  Camera, 
  Brain, 
  Shield, 
  CheckCircle,
  ArrowRight
} from 'lucide-react'

export function HowItWorksSection() {
  const steps = [
    {
      icon: Camera,
      title: "Citizen Reports Issue",
      description: "Citizens upload photos with GPS location data of civic problems like potholes, broken streetlights, or water leaks.",
      detail: "One-click reporting with automatic location detection and image verification",
      color: "from-blue-500 to-cyan-500"
    },
    {
      icon: Brain,
      title: "AI Analyzes & Prioritizes",
      description: "Machine learning algorithms assess severity, cost estimation, and public impact to determine priority levels instantly.",
      detail: "Smart categorization with cost prediction and resource allocation",
      color: "from-purple-500 to-pink-500"
    },
    {
      icon: Shield,
      title: "Blockchain Logs Task",
      description: "Every action, assignment, and update is recorded on an immutable blockchain ledger for complete transparency.",
      detail: "Tamper-proof audit trail with real-time citizen notifications",
      color: "from-green-500 to-emerald-500"
    },
    {
      icon: CheckCircle,
      title: "Agent Resolves & Verifies",
      description: "Assigned municipal agents resolve the issue and upload verification photos, completing the transparent cycle.",
      detail: "Quality assurance with citizen feedback and satisfaction rating",
      color: "from-orange-500 to-red-500"
    }
  ]

  return (
    <section id="how-it-works" className="py-24 bg-white dark:bg-gray-900">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        
        {/* Section Header */}
        <motion.div
          className="text-center mb-20"
          initial={{ opacity: 0, y: 30 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.8 }}
        >
          <h2 className="text-4xl md:text-5xl font-bold mb-6">
            <span className="text-foreground">How</span>
            <span className="bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent"> It Works</span>
          </h2>
          <p className="text-xl text-muted-foreground max-w-3xl mx-auto leading-relaxed">
            From citizen report to resolution - experience the seamless flow of AI-powered civic issue management
          </p>
        </motion.div>

        {/* Timeline */}
        <div className="relative">
          {/* Desktop Timeline Line */}
          <div className="hidden lg:block absolute top-32 left-0 right-0 h-1 bg-gradient-to-r from-blue-500 via-purple-500 via-green-500 to-orange-500 rounded-full">
            <motion.div
              className="h-full bg-gradient-to-r from-blue-500 via-purple-500 via-green-500 to-orange-500 rounded-full"
              initial={{ width: 0 }}
              whileInView={{ width: '100%' }}
              viewport={{ once: true }}
              transition={{ duration: 2, ease: "easeInOut" }}
            />
          </div>

          {/* Steps Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-8 lg:gap-4">
            {steps.map((step, index) => {
              const Icon = step.icon
              return (
                <motion.div
                  key={step.title}
                  className="relative"
                  initial={{ opacity: 0, y: 50 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true }}
                  transition={{ 
                    duration: 0.8, 
                    delay: index * 0.2,
                    ease: "easeOut"
                  }}
                >
                  {/* Step Number & Icon */}
                  <motion.div
                    className="flex flex-col items-center mb-6"
                    whileHover={{ scale: 1.05 }}
                  >
                    {/* Step Number */}
                    <div className="relative mb-4">
                      <motion.div
                        className={`w-20 h-20 rounded-full bg-gradient-to-r ${step.color} flex items-center justify-center shadow-lg`}
                        whileHover={{ 
                          scale: 1.1,
                          boxShadow: "0 20px 25px -5px rgba(0, 0, 0, 0.2)"
                        }}
                        transition={{ type: "spring", stiffness: 300 }}
                      >
                        <Icon className="w-8 h-8 text-white" />
                      </motion.div>
                      
                      {/* Step Number Badge */}
                      <motion.div
                        className="absolute -top-2 -right-2 w-8 h-8 bg-white dark:bg-gray-900 rounded-full flex items-center justify-center border-2 border-gray-200 dark:border-gray-700 font-bold text-sm"
                        initial={{ scale: 0 }}
                        whileInView={{ scale: 1 }}
                        viewport={{ once: true }}
                        transition={{ delay: index * 0.2 + 0.5, type: "spring", stiffness: 300 }}
                      >
                        {index + 1}
                      </motion.div>
                    </div>

                    {/* Arrow (Desktop only) */}
                    {index < steps.length - 1 && (
                      <motion.div
                        className="hidden lg:block absolute -right-8 top-8"
                        initial={{ opacity: 0, x: -20 }}
                        whileInView={{ opacity: 1, x: 0 }}
                        viewport={{ once: true }}
                        transition={{ delay: index * 0.2 + 0.8 }}
                      >
                        <ArrowRight className="w-6 h-6 text-muted-foreground" />
                      </motion.div>
                    )}
                  </motion.div>

                  {/* Content Card */}
                  <motion.div
                    whileHover={{ 
                      scale: 1.02,
                      boxShadow: "0 20px 25px -5px rgba(0, 0, 0, 0.1)"
                    }}
                    transition={{ type: "spring", stiffness: 300 }}
                  >
                    <Card className="border-0 shadow-lg hover:shadow-xl transition-all duration-300 glass">
                      <CardContent className="p-6 text-center">
                        <h3 className="text-xl font-bold mb-3 group-hover:text-blue-600 transition-colors">
                          {step.title}
                        </h3>
                        <p className="text-muted-foreground mb-4 leading-relaxed">
                          {step.description}
                        </p>
                        <div className={`inline-block px-3 py-1 rounded-full text-xs font-medium bg-gradient-to-r ${step.color} text-white`}>
                          {step.detail}
                        </div>
                      </CardContent>
                    </Card>
                  </motion.div>

                  {/* Mobile connector line */}
                  {index < steps.length - 1 && (
                    <motion.div
                      className="lg:hidden flex justify-center my-6"
                      initial={{ opacity: 0 }}
                      whileInView={{ opacity: 1 }}
                      viewport={{ once: true }}
                      transition={{ delay: index * 0.2 + 0.8 }}
                    >
                      <div className="w-px h-8 bg-gradient-to-b from-gray-300 to-gray-200 dark:from-gray-600 dark:to-gray-700" />
                    </motion.div>
                  )}
                </motion.div>
              )
            })}
          </div>
        </div>

        {/* Bottom Stats */}
        <motion.div
          className="grid grid-cols-2 md:grid-cols-4 gap-8 mt-20 pt-12 border-t border-border"
          initial={{ opacity: 0, y: 30 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.8, delay: 0.5 }}
        >
          {[
            { value: "2.4hrs", label: "Average Resolution Time" },
            { value: "98.2%", label: "Accuracy Rate" },
            { value: "70%", label: "Faster Than Traditional" },
            { value: "100%", label: "Transparency Score" }
          ].map((stat, index) => (
            <motion.div
              key={stat.label}
              className="text-center"
              whileHover={{ scale: 1.05 }}
            >
              <motion.div
                className="text-3xl font-bold bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent mb-2"
                initial={{ opacity: 0, scale: 0.5 }}
                whileInView={{ opacity: 1, scale: 1 }}
                viewport={{ once: true }}
                transition={{ delay: index * 0.1 + 0.8, type: "spring", stiffness: 300 }}
              >
                {stat.value}
              </motion.div>
              <div className="text-sm text-muted-foreground">
                {stat.label}
              </div>
            </motion.div>
          ))}
        </motion.div>
      </div>
    </section>
  )
}
