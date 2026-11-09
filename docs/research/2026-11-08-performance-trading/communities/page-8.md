# Parameters
URL: https://quantconnect.com/docs/v2/writing-algorithms/optimization/parameters

# Parameters

Documentation > Writing Algorithms > Optimization > Parameters

> Code examples are shown in Python. Append `?lang=csharp` to this URL for the C# version of this page.

## Introduction

Parameters are project variables that your algorithm uses to define the value of internal variables like indicator arguments or the length of lookback windows. Parameters are stored outside of your algorithm code, but we inject the values of the parameters into your algorithm when you run a backtest, deploy a live algorithm, or launch an optimization job. To use parameters, set some parameters in your project and then load them into your algorithm.

## Set Parameters

The process to set parameter values depends on the environment you use to write algorithms. See the tutorial in one of the following environments:

- Cloud Platform
- Local Platform
- LEAN CLI

## Get Parameters

To get a parameter value into your algorithm, call the `get_parameter` method of the algorithm class.

```python
# Get the parameter string-value with this matching key.
# Project parameters are useful for optimization or securing variables outside the source-code.
parameter_value = self.get_parameter("Parameter Name")

```

The `get_parameter` method returns a string by default. If you provide a default parameter value, the method returns the parameter value as the same data type as the default value. If there are no parameters in your project that match the name you pass to the method and you provide a default value to the method, it returns the default value. The following table describes the arguments the `get_parameter` method accepts:

| Argument | Data Type | Description | Default Value |
| --- | --- | --- | --- |
| `name` | `str` | The name of the parameter to get | |
| `default_value` | `str/int/double` | The default value to return | `None` |

The following example algorithm gets the values of parameters of each data type:

```python
# Example to get the values of parameters of each data type:
class ParameterizedAlgorithm(QCAlgorithm):
    def initialize(self) -> None:
        # Get the parameter value and return an integer.
        int_parameter_value = self.get_parameter("int_parameter_name", 100)

        # Get the parameter value and return a double.
        float_parameter_value = self.get_parameter("float_parameter_name", 0.95)

        # Get the parameter value as a string.
        string_parameter_value = self.get_parameter("parameter_name", "default_string_value")

        # Cast the string to an integer.
        parameter_value = int(string_parameter_value)

```

The parameter values are sent to your algorithm when you deploy the algorithm, so it's not possible to change the parameter values while the algorithm runs.

## Overfitting

Overfitting occurs when a function is fit too closely fit to a limited set of training data. Overfitting can occur in your trading algorithms if you have many parameters or select parameters values that worked very well in the p