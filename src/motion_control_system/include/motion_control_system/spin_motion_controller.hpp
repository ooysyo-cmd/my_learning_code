#ifndef MOTION_CONTROL_CONTROLLER_HPP
#define MOTION_CONTROL_CONTROLLER_HPP
#include "motion_control_interface.hpp"

namespace motion_control_system
{
    class SpinMotionController : public MotionControl
    {
        public:
            void start() override;
            void stop() override;
        private:
    };
}
#endif 