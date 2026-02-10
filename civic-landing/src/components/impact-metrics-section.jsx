import { motion } from 'framer-motion'
import { useEffect, useState } from 'react'
import { TrendingUp, Shield, Clock, Eye } from 'lucide-react'

export function ImpactMetricsSection() {
  const metrics = [
    {
      icon: TrendingUp,
      value: 70,
      suffix: "%",
      title: "Faster Resolution",
      description: "Average issue resolution time compared to traditional systems",
      color: "from-green-500 to-emerald-500"
    },
    {
      icon: Shield,
      value: 0,
      suffix: "%",
      title: "Manual Approval Fraud",
      description: "Zero corruption through blockchain-verified transparency",
      color: "from-blue-500 to-cyan-500"
    },
    {
      icon: Clock,
      value: 24,
      suffix: "hr",
      title: "Critical Issue SLA",
      description: "Maximum response time for emergency infrastructure issues",
      color: "from-purple-500 to-pink-500"
    },
    {
      icon: Eye,
      value: 10,
      suffix: "x",
      title: "Transparency",
      description: "Increased accountability through immutable audit trails",
      color: "from-orange-500 to-red-500"
    }
  ]

  return (
    <section className="py-24 bg-gradient-to-br from-gray-900 via-blue-900 to-purple-900 text-white overflow-hidden relative">
      {/* Background Effects */}
      <div className="absolute inset-0">
        <motion.div
          className="absolute top-0 left-1/4 w-96 h-96 bg-blue-500/20 rounded-full blur-3xl"
          animate={{
            scale: [1, 1.2, 1],
            opacity: [0.3, 0.5, 0.3],
          }}
          transition={{
            duration: 8,
            repeat: Infinity,
            ease: "easeInOut"
          }}
        />
        <motion.div
          className="absolute bottom-0 right-1/4 w-96 h-96 bg-purple-500/20 rounded-full blur-3xl"
          animate={{
            scale: [1.2, 1, 1.2],
            opacity: [0.5, 0.3, 0.5],
          }}
          transition={{
            duration: 10,
            repeat: Infinity,
            ease: "easeInOut",
            delay: 2
          }}
        />
      </div>

      <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        
        {/* Section Header */}
        <motion.div
          className="text-center mb-20"
          initial={{ opacity: 0, y: 30 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.8 }}
        >
          <h2 className="text-4xl md:text-6xl font-bold mb-6">
            <span className="bg-gradient-to-r from-white to-blue-200 bg-clip-text text-transparent">
              Measurable Impact
            </span>
          </h2>
          <p className="text-xl text-blue-100 max-w-3xl mx-auto leading-relaxed">
            Real results from cities that have transformed their governance with CivicLens
          </p>
        </motion.div>

        {/* Metrics Grid */}
        <motion.div
          className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8"
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          viewport={{ once: true }}
          transition={{ duration: 0.8, delay: 0.3 }}
        >
          {metrics.map((metric, index) => {
            const Icon = metric.icon
            
            return (
              <motion.div
                key={metric.title}
                className="relative group"
                initial={{ opacity: 0, y: 50 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ 
                  duration: 0.8, 
                  delay: index * 0.2,
                  ease: "easeOut"
                }}
              >
                {/* Card */}
                <motion.div
                  className="relative glass rounded-2xl p-8 border border-white/10 hover:border-white/20 transition-all duration-500 backdrop-blur-xl"
                  whileHover={{ 
                    scale: 1.05,
                    boxShadow: "0 25px 50px -12px rgba(0, 0, 0, 0.5)"
                  }}
                >
                  {/* Icon */}
                  <motion.div
                    className={`w-16 h-16 rounded-xl bg-gradient-to-r ${metric.color} flex items-center justify-center mb-6 group-hover:scale-110 transition-transform duration-300`}
                    whileHover={{ rotate: 5 }}
                  >
                    <Icon className="w-8 h-8 text-white" />
                  </motion.div>

                  {/* Animated Counter */}
                  <motion.div className="mb-4">
                    <CountUpAnimation
                      value={metric.value}
                      suffix={metric.suffix}
                      delay={index * 0.2 + 0.5}
                    />
                  </motion.div>

                  {/* Title */}
                  <motion.h3
                    className="text-xl font-bold mb-3 group-hover:text-blue-300 transition-colors duration-300"
                    initial={{ opacity: 0 }}
                    whileInView={{ opacity: 1 }}
                    viewport={{ once: true }}
                    transition={{ delay: index * 0.2 + 0.8 }}
                  >
                    {metric.title}
                  </motion.h3>

                  {/* Description */}
                  <motion.p
                    className="text-sm text-blue-100 leading-relaxed"
                    initial={{ opacity: 0 }}
                    whileInView={{ opacity: 1 }}
                    viewport={{ once: true }}
                    transition={{ delay: index * 0.2 + 1.0 }}
                  >
                    {metric.description}
                  </motion.p>

                  {/* Hover Glow Effect */}
                  <motion.div
                    className={`absolute inset-0 rounded-2xl bg-gradient-to-r ${metric.color} opacity-0 group-hover:opacity-10 transition-opacity duration-500 pointer-events-none`}
                  />
                </motion.div>

                {/* Background Glow */}
                <motion.div
                  className={`absolute inset-0 rounded-2xl bg-gradient-to-r ${metric.color} opacity-20 blur-xl scale-110 group-hover:scale-125 transition-transform duration-500 -z-10`}
                />
              </motion.div>
            )
          })}
        </motion.div>

        {/* Bottom CTA */}
        <motion.div
          className="text-center mt-20"
          initial={{ opacity: 0, y: 30 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.8, delay: 1.0 }}
        >
          <p className="text-lg text-blue-100 mb-8 max-w-2xl mx-auto">
            Join hundreds of cities that have already transformed their civic infrastructure management
          </p>
          <motion.button
            className="bg-gradient-to-r from-white to-blue-100 text-gray-900 px-10 py-4 rounded-xl font-bold text-lg hover:from-blue-50 hover:to-white transition-all duration-300 shadow-lg hover:shadow-xl"
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
          >
            Start Your Transformation
          </motion.button>
        </motion.div>
      </div>
    </section>
  )
}

// Animated Counter Component
function CountUpAnimation({ value, suffix, delay = 0 }) {
  const [count, setCount] = useState(0)
  const [hasAnimated, setHasAnimated] = useState(false)

  useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting && !hasAnimated) {
          setHasAnimated(true)
          
          const duration = 2000 // 2 seconds
          const steps = 60
          const stepDuration = duration / steps
          const increment = value / steps

          let currentCount = 0
          const timer = setInterval(() => {
            currentCount += increment
            if (currentCount >= value) {
              setCount(value)
              clearInterval(timer)
            } else {
              setCount(Math.floor(currentCount))
            }
          }, stepDuration)

          return () => clearInterval(timer)
        }
      },
      { threshold: 0.5 }
    )

    const element = document.getElementById(`counter-${value}-${suffix}`)
    if (element) {
      observer.observe(element)
    }

    return () => observer.disconnect()
  }, [value, suffix, hasAnimated])

  return (
    <motion.div
      id={`counter-${value}-${suffix}`}
      className="text-5xl md:text-6xl font-bold bg-gradient-to-r from-white to-blue-200 bg-clip-text text-transparent"
      initial={{ scale: 0.5, opacity: 0 }}
      whileInView={{ scale: 1, opacity: 1 }}
      viewport={{ once: true }}
      transition={{ 
        delay,
        type: "spring", 
        stiffness: 300,
        damping: 20
      }}
    >
      {count}{suffix}
    </motion.div>
  )
}
